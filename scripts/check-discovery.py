"""Run on the repo or with a site-content-publisher bundle directory."""
import json, sys, re, runpy
from pathlib import Path
from urllib.parse import urljoin,urlsplit,unquote
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup

connected=runpy.run_path(str(Path(__file__).with_name('focus.py')))['connected']
root=Path.cwd()
stage=Path(sys.argv[1])/'stage' if len(sys.argv)>1 else root
origin='https://nowfeed.co.kr/'
def file(name):
    return stage/name if (stage/name).is_file() else root/name
def document(path):
    return BeautifulSoup(file(path+'index.html').read_text(encoding='utf8'),'html.parser')
def text(n):return ' '.join(n.stripped_strings)
posts=json.loads(file('data/posts.json').read_text(encoding='utf8'))
home=document('')
urls=[origin+p['url'] for p in posts]
assert len(urls)==len(set(urls))==len(set(p['title'] for p in posts))
assert [urljoin(origin,a['href']) for a in home.select('#story-grid a')]==urls
assert [urljoin(origin,a['href']) for a in home.select('#latest-stories a')]==urls[:3]
assert [a.text for a in home.select('#story-grid a h3')]==[p['title'] for p in posts]
sm=[n.text for n in ET.parse(file('sitemap.xml')).findall('.//{*}loc')]
topics=set('topics/'+p['topic']+'/' for p in posts)
collections=json.loads(file('scripts/collections.json').read_text(encoding='utf8'))
extra={'topics/'+c['key']+'/' for c in collections}
assert len(set(sm))==len(sm) and set(sm)==set(urls)|{origin+x for x in topics|extra|{'topics/','','about/','contact/','privacy/','terms/'}}
rss=ET.parse(file('rss.xml')).findall('channel/item')
assert [i.findtext('link') for i in rss]==[i.findtext('guid') for i in rss]==urls[:20]
for i,p in zip(rss,posts):
    assert i.findtext('title')==p['title'] and '<p>' in i.findtext('description') and 'pann.nate.com' not in i.findtext('description')
docs={url:document(url[len(origin):]) for url in sm}
for url,d in docs.items():
    assert d.select_one('link[rel=canonical]')['href']==url and not d.select('meta[name=robots][content*=noindex]'),url
    for a in d.select('[href],[src]'):
        u=urlsplit(urljoin(url,a.get('href',a.get('src'))))
        if u.netloc!='nowfeed.co.kr':continue
        name=unquote(u.path).lstrip('/')
        assert file(name).is_file() or file(name+'/index.html' if name else 'index.html').is_file(),(url,name)
hubs={}
for path in extra:
    page=docs[origin+path]
    cases=page.select('.nf-case')
    assert len(cases)>=3 and docs[origin+'topics/'].select_one(f'a[href="/{path}"]')
    assert len(cases)==len({e.select_one('.nf-lead')['href'] for e in cases})
    hubs[path]={urljoin(origin,e.select_one('.nf-lead')['href']) for e in cases}
    for case in cases:
        src=docs[urljoin(origin,case.select_one('.nf-lead')['href'])]
        assert case.select_one('[data-poll]')['data-poll']==src.body['data-story-id']
        assert text(case.h3)==text(src.select_one('#vote-title'))
        for tag,choice in zip(case.select('.nf-compare div'),src.select('[data-vote] strong')):
            assert text(choice) in text(tag)
for topic in topics:
    assert [urljoin(origin,n['href']) for n in docs[origin+topic].select('.nf-tile')]==[u for u,p in zip(urls,posts) if topic=='topics/'+p['topic']+'/']
for url,p in zip(urls,posts):
    d=docs[url]
    data=json.loads(d.select_one('script[type="application/ld+json"]').string)
    assert data['headline']==p['title']==text(d.h1)==d.select_one('meta[property="og:title"]')['content']
    assert data['description']==p['summary']==d.select_one('meta[name=description]')['content']
    assert d.body['data-story-id']==p.get('communityId',p['id'])
    assert data['mainEntityOfPage']['@id']==url and data['mainEntityOfPage']['breadcrumb']['itemListElement'][-1]['item']==url
    assert file(data['image'].split(origin)[1]).is_file()
    assert len(d.select('[data-vote]'))==2 and d.select_one('#comment-form') and d.select_one('#share-button')
    assert d.select_one('link[type="application/rss+xml"]')['href']==origin+'rss.xml'
    assert 'G-M99DTHDB7Z' in str(d) and 'pann.nate.com' not in str(d)
    related=[urljoin(url,a['href']) for a in d.select('.nf-row a')]
    assert url not in related and len(related)==len(set(related))>=2 and set(related)<=set(urls)
    assert all(posts[urls.index(other)]['topic']==p['topic'] or connected(p,posts[urls.index(other)]) or any({url,other}<=group for group in hubs.values()) for other in related)
    if d.select_one('.story-cover img'):
        webp=d.select_one('.story-cover picture source[type="image/webp"]')
        assert webp and p['thumbnail'] in webp['srcset']
        for opt in webp['srcset'].split(','):
            raw=file(opt.split()[0].lstrip('/')).read_bytes()
            assert raw[:4]==b'RIFF' and raw[8:12]==b'WEBP'
    old=root/p['url']/'index.html'
    if stage!=root and old.exists():
        before=BeautifulSoup(old.read_text(encoding='utf8'),'html.parser')
        def story(doc):
            return [text(n) for n in doc.select('.story-body > p') if not (n.a and text(n).startswith('관련 사연'))]
        assert story(before)==story(d) and text(before.select_one('.vote-panel'))==text(d.select_one('.vote-panel')),url
        assert before.body['data-story-id']==d.body['data-story-id']
print('OK:',len(posts),'stories,',len(topics),'topics,',len(sm),'sitemap URLs,',len(rss),'RSS items')
