from grants import project, eligible, isolate, audit

d = '10.1234/a'
c = {'rows':[[d,'W7',['03vek6s52'],[[42,'Correction','2015-01-01','10.1234/b','J','17','24']]]]}
a = eligible(c)
example = """<PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>17</PMID>
<Article><GrantList><Grant><Agency>A</Agency><Country>Canada</Country><GrantID>AB-12</GrantID></Grant></GrantList></Article>
<CommentsCorrectionsList><CommentsCorrections RefType="ErratumIn"><PMID>24</PMID></CommentsCorrections></CommentsCorrectionsList>
</MedlineCitation><PubmedData><ArticleIdList><ArticleId IdType="doi">10.1234/a</ArticleId></ArticleIdList></PubmedData>
</PubmedArticle></PubmedArticleSet>"""
assert project(example,['17'],a)[0]['grants']==[('Canada','A','AB-12')]
for k,v in [('ErratumIn','ErratumFor'),('24','21'),(d,d+'1'),('AB-12','')]:
    assert not project(example.replace(k,v),['17'],a)
try:
    project(example,['17','18'],a)
    raise AssertionError('incomplete batch accepted')
except ValueError:
    pass
for raw in [example,example.replace('</PubmedArticleSet>',
    '<PubmedArticle><MedlineCitation><PMID>999</PMID></MedlineCitation></PubmedArticle></PubmedArticleSet>')]:
    good,rows=isolate(raw,['17','18'],a)
    assert good==['17'] and len(rows)==1
    audit(dict(ids=good,requested=['17','18'],sha256='0'*64,rows=rows),['17','18'],a)
duplicate=example.replace('</PubmedArticleSet>',
    '<PubmedArticle><MedlineCitation><PMID>17</PMID></MedlineCitation></PubmedArticle></PubmedArticleSet>')
try:
    isolate(duplicate,['17','18'],a)
    raise AssertionError('duplicate identifiers must be quarantined')
except ValueError:
    pass
c['rows'].append([d+'2','W8',[],c['rows'][0][3]])
assert not eligible(c)
print('Passed original DOI, PMID, notice direction and funding reference checks')
