from io import StringIO
from actions import compare

def article(i,rel,target):
    return f"""<PubmedArticle><MedlineCitation><PMID>{i}</PMID>
    <CommentsCorrectionsList><CommentsCorrections RefType="{rel}"><PMID>{target}</PMID>
    </CommentsCorrections></CommentsCorrectionsList></MedlineCitation>
    <PubmedData><ArticleIdList><ArticleId IdType="doi">X</ArticleId></ArticleIdList></PubmedData></PubmedArticle>"""

def run(a,b):
    xml=StringIO('<PubmedArticleSet>'+a+b+'</PubmedArticleSet>')
    return next(compare([dict(pmid=1,doi='x',notices=[['Withdrawal',2]])],xml))['review']

a=article(1,'RetractionIn',2)
b=article(2,'RetractionOf',1)
assert run(a,b)[0].startswith('encoded links present')
assert run(a,'')==['missing notice 2']
assert run(a,article(2,'RetractionIn',1))==['check direction 2']
assert 'review additional ErratumIn 3' in run(article(1,'ErratumIn',3),b)
try:
    run(a,a)
except ValueError:
    pass
else:
    raise AssertionError('duplicate accepted')
