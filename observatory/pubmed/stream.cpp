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
static unsigned mask;
static int fieldDepth;
static bool seenRoot;
static void require(bool ok) {
    if (!ok) { fputs("Invalid PubMed stream\n", stderr); exit(2); }
}
static void emit() {
    unsigned pmid=0;
    auto r=from_chars(id.data(), id.data()+id.size(), pmid);
    require(r.ec==errc() && r.ptr==id.data()+id.size() && pmid && pmid<100000000);
    for(char &c:abstractText) if(c=='\n'||c=='\t'||c=='\r') c=' ';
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
    if(n==1){require(t=="PubmedArticleSet");seenRoot=true;}
    if(n==2){
        require(t=="PubmedArticle"||t=="DeleteCitation"||t=="PubmedBookArticle");
        kind=t; mask=kind=="PubmedArticle"?1:(kind=="DeleteCitation"?0:2048);
        id.clear();abstractText.clear();
    }
    if((n==3 && kind=="DeleteCitation" && t=="PMID") ||
       (n==4 && (path[2]=="MedlineCitation" || path[2]=="BookDocument") && t=="PMID") ||
       (n==6 && path[2]=="MedlineCitation" && path[3]=="Article" &&
        ((path[4]=="Abstract" && t=="AbstractText") ||
         (path[4]=="PublicationTypeList" && t=="PublicationType")))){
        field.clear();fieldDepth=int(n);
    }
    if(n==5 && path[2]=="MedlineCitation" && path[3]=="CommentsCorrectionsList" && t=="CommentsCorrections")
        for(;*attrs;attrs+=2) if(string(attrs[0])=="RefType")setFlag(rel,attrs[1]);
}
static void XMLCALL chars(void*,const char *s,int n){
    if(fieldDepth){require(field.size()+n<16000000);field.append(s,n);}
}
static void XMLCALL finish(void*,const char*){
    auto n=path.size();
    if(fieldDepth==int(n)){
        if(path.back()=="PMID"){
            require(id.empty());id=field;
            if(kind=="DeleteCitation")emit();
        }else if(path.back()=="PublicationType"){
            setFlag(pt,field=="Retraction of Publication"?"Retraction Notice":field);
        }else{
            if(field.find_first_not_of(" \t\r\n")!=string::npos)mask|=2;
            if(!abstractText.empty())abstractText+=' ';
            abstractText+=field;
            require(abstractText.size()<16000000);
        }
        fieldDepth=0;
    }
    if(n==2 && kind!="DeleteCitation")emit();
    path.pop_back();
}
static void XMLCALL noEntity(void*,const XML_Char*,int,const XML_Char*,int,
             const XML_Char*,const XML_Char*,const XML_Char*,const XML_Char*){require(false);}
int main(int argc,char **argv){
    require(argc==2);
    auto xml=XML_ParserCreate(nullptr);
    require(xml!=nullptr);
    XML_SetElementHandler(xml,start,finish);
    XML_SetCharacterDataHandler(xml,chars);
    XML_SetEntityDeclHandler(xml,noEntity);
    gzFile f=gzopen(argv[1],"rb");
    require(f!=nullptr && !gzdirect(f));
    char buf[65536];
    for(;;){
        int n=gzread(f,buf,sizeof(buf));
        require(n>=0 && XML_Parse(xml,buf,n,n==0)==XML_STATUS_OK);
        if(!n)break;
    }
    require(gzclose(f)==Z_OK && seenRoot && path.empty() && fflush(stdout)==0);
    XML_ParserFree(xml);
}
