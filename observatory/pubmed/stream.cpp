// Streaming projection for the NLM PubmedArticleSet DTD. Build with -lexpat -lz.
// Output is a private pipe to the Python exact checker, never an Actions log.
#include <expat.h>
#include <zlib.h>
#include <charconv>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
#include <algorithm>
using namespace std;
using Strings = vector<string>;
static Strings path;
static string id, abstractText, field, kind;
struct Section { string label, category, text; };
static vector<Section> sections;
static string fieldLabel, fieldCategory;
static size_t abstractSize;
static bool sectionAware;
static void flattenLine(string &s) {
    for(char &c:s) if(c=='\n'||c=='\t'||c=='\r') c=' ';
}
static unsigned mask;
static int fieldDepth, scriptDepth;
static bool seenRoot;
static void require(bool ok,const char *reason="validation") {
    if (!ok) {
        if(sectionAware)fprintf(stderr,"Invalid PubMed stream (%s)\n",reason);
        else fputs("Invalid PubMed stream\n",stderr);
        exit(2);
    }
}
static void emit() {
    unsigned pmid=0;
    auto r=from_chars(id.data(), id.data()+id.size(), pmid);
    require(r.ec==errc() && r.ptr==id.data()+id.size() && pmid && pmid<100000000,"primary PMID");
    if(sectionAware){
        // S2 is a separate transient protocol. XML 1.0 disallows 0x1f and 0x1e.
        printf("%u\t%u\tS2M",pmid,mask);
        size_t ordinal=0;
        for(auto &section:sections){
            for(const string *s:{&section.label,&section.category,&section.text}){
                require(s->find('\x1e')==string::npos && s->find('\x1f')==string::npos);
            }
            flattenLine(section.label); flattenLine(section.category); flattenLine(section.text);
            printf("\x1f%zu\x1e%s\x1e%s\x1e%s",++ordinal,section.label.c_str(),
                   section.category.c_str(),section.text.c_str());
        }
        putchar('\n');
        id.clear();
        return;
    }
    flattenLine(abstractText);
    // Suppress text that cannot contain a percentage pair.
    if (abstractText.find('%')==string::npos || abstractText.find('(')==string::npos)
        abstractText.clear();
    printf("%u\t%u\t%s\n",pmid,mask,abstractText.c_str());
    id.clear();
}
static const Strings rel={"RetractionIn","RetractionOf","ErratumIn","ErratumFor",
                          "ExpressionOfConcernIn","ExpressionOfConcernFor",
                          "CorrectedandRepublishedIn","CorrectedandRepublishedFrom"};
static const Strings pt={"Retracted Publication","Retraction Notice","","Published Erratum",
                         "","Expression of Concern","","Corrected and Republished Article"};
static void setFlag(const Strings &list, const string &name) {
    if(name.empty())return;
    for(size_t i=0;i<list.size();++i) if(list[i]==name) mask|=1u<<(i+3);
}
static void XMLCALL start(void*,const char *tag,const char **attrs) {
    path.emplace_back(tag);
    auto n=path.size();
    const string &t=path.back();
    if(n==1){require(t=="PubmedArticleSet","root element");seenRoot=true;}
    if(n==2){
        require(t=="PubmedArticle"||t=="DeleteCitation"||t=="PubmedBookArticle","record element");
        kind=t; mask=kind=="PubmedArticle"?1:(kind=="DeleteCitation"?0:2048);
        id.clear();abstractText.clear();sections.clear();abstractSize=0;
    }
    if((n==3 && kind=="DeleteCitation" && t=="PMID") ||
       (n==4 && (path[2]=="MedlineCitation" || path[2]=="BookDocument") && t=="PMID") ||
       (n==6 && path[2]=="MedlineCitation" && path[3]=="Article" &&
        ((path[4]=="Abstract" && t=="AbstractText") ||
         (path[4]=="PublicationTypeList" && t=="PublicationType")))){
        field.clear();fieldDepth=int(n);
        if(sectionAware && t=="AbstractText"){
            fieldLabel.clear();fieldCategory.clear();
            for(const char **a=attrs;*a;a+=2){
                if(string(a[0])=="Label")fieldLabel=a[1];
                else if(string(a[0])=="NlmCategory")fieldCategory=a[1];
            }
        }
    }
    if(sectionAware && fieldDepth && n>size_t(fieldDepth) &&
       path[size_t(fieldDepth)-1]=="AbstractText" && !scriptDepth &&
       (t=="sub" || t=="sup")){
        field+='\x1d';
        scriptDepth=int(n);
    }
    if(n==5 && path[2]=="MedlineCitation" && path[3]=="CommentsCorrectionsList" && t=="CommentsCorrections")
        for(;*attrs;attrs+=2) if(string(attrs[0])=="RefType")setFlag(rel,attrs[1]);
}
static void XMLCALL chars(void*,const char *s,int n){
    if(fieldDepth){require(field.size()+n<16000000,"field size");field.append(s,n);}
}
static void XMLCALL finish(void*,const char*){
    auto n=path.size();
    if(sectionAware && scriptDepth==int(n)){
        field+='\x1d';
        scriptDepth=0;
    }
    if(fieldDepth==int(n)){
        if(path.back()=="PMID"){
            require(id.empty(),"duplicate primary PMID");id=field;
            if(kind=="DeleteCitation")emit();
        }else if(path.back()=="PublicationType"){
            setFlag(pt,field=="Retraction of Publication"?"Retraction Notice":field);
        }else{
            if(field.find_first_not_of(" \t\r\n")!=string::npos)mask|=2;
            if(sectionAware){
                abstractSize+=field.size()+fieldLabel.size()+fieldCategory.size()+3;
                require(abstractSize<16000000,"section size");
                sections.push_back({fieldLabel,fieldCategory,field});
            }else{
                if(!abstractText.empty())abstractText+=' ';
                abstractText+=field;
                require(abstractText.size()<16000000,"abstract size");
            }
        }
        fieldDepth=0;
    }
    if(n==2 && kind!="DeleteCitation")emit();
    path.pop_back();
}
static void XMLCALL noEntity(void*,const XML_Char*,int,const XML_Char*,int,
             const XML_Char*,const XML_Char*,const XML_Char*,const XML_Char*){require(false,"entity declaration");}
// The official NLM beta file 26n0009 declares lowercase "ascii". Expat
// does not recognize it. In preview mode only, enforce strict seven-bit ASCII;
// numeric character references remain the XML parser's responsibility.
static int XMLCALL previewEncoding(void*,const XML_Char *name,XML_Encoding *encoding){
    if(string(name)!="ascii")return XML_STATUS_ERROR;
    for(int i=0;i<256;++i)encoding->map[i]=i<128?i:-1;
    encoding->data=nullptr;
    encoding->convert=nullptr;
    encoding->release=nullptr;
    return XML_STATUS_OK;
}
int main(int argc,char **argv){
    sectionAware=argc==3 && string(argv[1])=="--section-aware";
    require(argc==2 || sectionAware,"arguments");
    auto xml=XML_ParserCreate(nullptr);
    require(xml!=nullptr,"XML allocation");
    XML_SetElementHandler(xml,start,finish);
    XML_SetCharacterDataHandler(xml,chars);
    XML_SetEntityDeclHandler(xml,noEntity);
    if(sectionAware)XML_SetUnknownEncodingHandler(xml,previewEncoding,nullptr);
    gzFile f=gzopen(argv[sectionAware?2:1],"rb");
    require(f!=nullptr && !gzdirect(f),"gzip header");
    char buf[65536];
    for(;;){
        int n=gzread(f,buf,sizeof(buf));
        require(n>=0,"gzip read");
        if(XML_Parse(xml,buf,n,n==0)!=XML_STATUS_OK){
            if(sectionAware)fprintf(stderr,"XML error: %s\n",XML_ErrorString(XML_GetErrorCode(xml)));
            require(false,"XML parse");
        }
        if(!n)break;
    }
    require(gzclose(f)==Z_OK && seenRoot && path.empty() && fflush(stdout)==0,"stream finalization");
    XML_ParserFree(xml);
}
