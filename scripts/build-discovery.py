"""Refresh a prepared publisher bundle before validation and apply. No live writes."""
import runpy
import sys, json, hashlib, subprocess, re
from pathlib import Path
from html import escape as esc
from datetime import datetime
from email.utils import format_datetime
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup

TOPICS = {
    'work': ('직장 생활', '회식비부터 퇴사 후 업무 연락까지, 직장에서 동료와 생각이 엇갈린 순간들을 모았습니다.'),
    'lunch': ('직장인 점심', '메뉴 통일, 식비 부담, 반찬 나누기까지 매일 함께 먹는 점심시간에 생긴 고민입니다.'),
    'service': ('손님과 가게', '카페와 식당에서 생긴 주문, 서비스, 팁 문제를 손님과 사장님, 직원들의 사연으로 만나보세요.'),
    'commute': ('출퇴근과 이동', '카풀비와 택시비를 나누는 일부터 가족의 공항 픽업 부탁까지, 함께 이동하며 생긴 이야기입니다.'),
    'wedding': ('결혼 준비와 하객', '청첩장을 받았을 때부터 결혼식 당일까지, 예비부부와 하객이 직접 겪은 고민입니다.'),
    'inlaws': ('시댁과 친정', '양가에 연락하는 횟수, 가족 방문과 생일 준비를 두고 서로 다른 기대가 부딪힌 사연입니다.'),
    'holidays': ('명절과 가족 행사', '설과 추석의 방문 순서, 양가 행사와 용돈을 두고 가족들이 나눈 이야기를 읽어보세요.'),
    'couples': ('부부 생활', '집안일 분담부터 식사와 육아까지, 함께 살며 마주한 크고 작은 선택을 모았습니다.'),
    'family': ('부모님과 형제자매', '부모님의 노후와 새 인연, 가족이 함께 보내는 시간을 둘러싼 고민을 담았습니다.'),
    'life': ('이웃과 일상', '층간소음과 집 방문, 친구 사이의 부탁처럼 평범한 하루를 바꾼 사연입니다.'),
}
SITE = 'https://nowfeed.co.kr'
B = Path(sys.argv[1]).resolve()
M = json.loads((B/'manifest.json').read_text(encoding='utf-8-sig'))
ROOT, STAGE = Path(M['root']), B/'stage'
assert M['site']=='nowfeed' and M['state']=='prepared' and M['origin']==SITE
assert subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()==M['base_head']

def source(name):
    return STAGE/name if (STAGE/name).is_file() else ROOT/name

def read(name):
    return source(name).read_text(encoding='utf-8-sig')

def write(name, content):
    target = STAGE/name
    if not target.exists() and (ROOT/name).exists() and read(name)==content:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content,encoding='utf8',newline='\n')

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None

def encode(data):
    return json.dumps(data,ensure_ascii=False).replace('<',r'\u003c')

def soup(html):
    return BeautifulSoup(html,'html.parser')

def render(s):
    return str(s).rstrip()+'\n'

def common(s):
    for sel in ['link[href^="/css/topics.css"]','link[type="application/rss+xml"]','script[src^="/js/discovery.js"]']:
        for n in s.select(sel): n.decompose()
    s.head.append(s.new_tag('link',href='/css/topics.css?v=20261223',rel='stylesheet'))
    s.head.append(s.new_tag('script',attrs={'src':'/js/discovery.js?v=20261223','defer':''}))
    s.head.append(s.new_tag('link',rel='alternate',type='application/rss+xml',href=SITE+'/rss.xml',title='나우피드 최신 사연'))

def thumb(p):
    return f'<img loading="lazy" decoding="async" src="{p["thumbnail"]}" alt="{esc(p["title"])}">'

def crumbs(items):
    return {'@type':'BreadcrumbList','itemListElement':[
        {'@type':'ListItem','position':i,'name':name,'item':SITE+path}
        for i,(name,path) in enumerate(items,1)]}

def topic_url(key):
    return '/topics/'+key+'/'

posts=json.loads(read('data/posts.json'))
assert posts and len({p['id'] for p in posts})==len(posts)
assert len({p['url'] for p in posts})==len(posts)
jobs=[]
for p in posts:
    assert re.fullmatch('[a-z0-9-]+',p['id']) and re.fullmatch(r'articles/\d{4}/\d{2}/[a-z0-9-]+/',p['url'])
    if not p.get('topic') in TOPICS:
        raise ValueError(f"Choose a topic for {p['id']} from {list(TOPICS)} in staged data/posts.json")
    key=p['id']
    src='images/og-'+key+'.png'
    for folder,width,quality in [('list',640,83),('story',1320,81)]:
        if folder=='story' and 'story-cover' not in read(p['url']+'index.html'):
            continue
        dest='images/'+folder+'/'+key+'.webp'
        staged=(STAGE/src).exists()
        if not source(dest).exists() or (staged and not (STAGE/dest).exists()):
            jobs.append(dict(src=src,dest=dest,width=width,quality=quality,staged=staged))
    p['thumbnail']='/images/list/'+key+'.webp'
if jobs:
    subprocess.run(['node',str(Path(__file__).with_name('story-thumbnails.cjs'))],
        input=json.dumps(dict(root=str(ROOT),stage=str(STAGE),items=jobs)).encode(),check=True)
posts.sort(key=lambda p:datetime.fromisoformat(p['publishedAt']),reverse=True)
write('data/posts.json',json.dumps(posts,ensure_ascii=False,indent=2)+'\n')
groups={k:[p for p in posts if p['topic']==k] for k in TOPICS}
by_path={'/'+p['url']:p for p in posts}
focus=runpy.run_path(str(Path(__file__).with_name('focus.py')))
collections=json.loads(read('scripts/collections.json'))
ids={p['id']:p for p in posts}
membership,suggestions=focus['prepare'](posts,collections)
assert len(set(c['key'] for c in collections)|set(TOPICS))==len(collections)+len(TOPICS)
polls={}
home=soup(read('index.html'))
for tag in home.select('script[src*="/js/home.js"]'):tag['src']='/js/home.js?v=20261223'
for el in home.select('.nf-guides'):el.decompose()
common(home)
for selector in ['#story-grid a.story','#latest-stories a']:
    cards=home.select(selector)
    expected=list(by_path) if selector.startswith('#story') else list(by_path)[:3]
    assert [a['href'] for a in cards]==expected,'Check fallback: '+selector
    for card in cards:
        p=by_path[card['href']]
        card.img['alt']=''
        card.h3.string=p['title']
        card.img['src']=p['thumbnail']
        if card.has_attr('data-summary'): card['data-summary']=p['summary']
for el in home.select('.topic-strip'): el.decompose()
strip='<div class="wrap topic-strip"><a href="/topics/">주제별 모아보기 <span>↗</span></a>'
strip+=''.join(f'<a href="{topic_url(k)}">{v[0]}</a>' for k,v in TOPICS.items())+'</div>'
home.select_one('#stories').insert_before(soup(strip).div)
shelf=soup(focus['shelf'](collections)).div
shelf['class'].append('wrap')
home.select_one('.topic-strip').insert_before(shelf)
write('index.html',render(home))
brand={'@type':'Organization','name':'나우피드','url':SITE+'/'}
root_crumb=[('나우피드','/'),('주제별 사연','/topics/')]
rss_body={}
for p in posts:
    key=p['topic']
    path=p['url']+'index.html'
    s=soup(read(path))
    common(s)
    url=SITE+'/'+p['url']
    assert s.body['data-story-id']==p.get('communityId',p['id'])
    assert s.select_one('link[rel="canonical"]')['href']==url
    title,desc=p['title'],p['summary']
    s.title.string=title+' | 나우피드'
    s.select_one('#story-title').string=title
    for n in s.select('meta[name="keywords"]'): n.decompose()
    for selector,value in [('meta[property="og:title"],meta[name="twitter:title"]',title),
                           ('meta[name="description"],meta[property="og:description"],meta[name="twitter:description"]',desc)]:
        for n in s.select(selector): n['content']=value
    image=SITE+'/images/og-'+p['id']+'.png'
    for n in s.select('meta[property="og:image"],meta[name="twitter:image"]'): n['content']=image
    alt=s.select_one('.story-cover img')
    s.select_one('meta[property="og:image:alt"]')['content']=alt['alt'] if alt else title
    if alt:
        pic=alt.find_parent('picture')
        if pic:pic.replace_with(alt.extract())
        pic=s.new_tag('picture')
        alt.wrap(pic)
        pic.insert(0,s.new_tag('source',attrs={'type':'image/webp','srcset':f'{p["thumbnail"]} 640w, /images/story/{p["id"]}.webp 1320w','sizes':'(max-width: 940px) 94vw, 900px'}))
        alt['fetchpriority']='high'
    for script in s.select('script[src*="/js/comments.js"]'): script['src']='/js/comments.js?v=20261223'
    polls[p['id']]=(s.select_one('#vote-title').get_text(' ',strip=True),
        [s.select_one(f'[data-vote="{k}"] strong').get_text(' ',strip=True) for k in ('positive','negative')])
    topic=TOPICS[key][0]
    link=topic_url(key)
    schema={'@context':'https://schema.org','@type':'Article','headline':title,
        'description':desc,'inLanguage':'ko-KR','articleSection':topic,'image':image,
        'datePublished':p['publishedAt'],'dateModified':p['updatedAt'],
        'author':dict(brand,url=SITE+'/about/'),'publisher':brand,
        'mainEntityOfPage':{'@type':'WebPage','@id':url,'breadcrumb':crumbs(root_crumb+[(topic,link),(title,'/'+p['url'])])}}
    s.select_one('script[type="application/ld+json"]').string=encode(schema)
    for n in s.select('.nf-related,.nf-crumb,.nf-jump'): n.decompose()
    for n in s.select('.story-body > p'):
        if n.a and n.get_text(strip=True).startswith('관련 사연 ·'): n.decompose()
    breadcrumb=f'<div class="nf-crumb"><a href="/">홈</a> / <a href="/topics/">주제별 사연</a> / <a href="{link}">{topic}</a></div>'
    s.select_one('#story-title').insert_before(soup(breadcrumb).div)
    related=suggestions[p['id']]
    focus_links=membership[p['id']]
    if focus_links:
        c=focus_links[0]
        link=topic_url(c['key'])
        topic=c['label']
        jump=f'<a class="nf-jump" href="{link}"><span>사연 비교</span>{esc(topic)} · {len(c["items"])}편 보기 ↗</a>'
        s.select_one('.vote-panel').insert_after(soup(jump).a)
    links=''.join(f'<a href="/{q["url"]}">{thumb(q)}<strong>{esc(q["title"])}</strong></a>' for q in related)
    section=f'<section class="nf-related" aria-label="관련 사연"><div><h2>함께 읽을 사연</h2><a href="{link}">{topic} 더 보기 ↗</a></div><div class="nf-row">{links}</div></section>'
    s.select_one('.content-grid').append(soup(section).section)
    write(path,render(s))
    if p in posts[:20]:
        rss_body[url]=f'<p><img src="{image}" alt="{esc(title)}"></p>'+''.join(
            '<p>'+esc(n.get_text(' ',strip=True))+'</p>' for n in s.select('.story-body > p:not(.story-opinion-prompt)'))

def topic_page(key=None,collection=None):
    title,desc=TOPICS[key] if key else ('주제별 사연','직장 점심부터 결혼식과 명절까지, 궁금한 주제를 골라 사연을 읽고 투표해 보세요.')
    if collection:
        key=collection['key']
        title,desc=collection['label'],collection['description']
        items=[ids[x['id']] for x in collection['items']]
    else:
        items=groups[key] if key else list(TOPICS)
    page=topic_url(key) if key else '/topics/'
    heading=title+' 사연' if key else title
    meta_title=heading+' 모아보기 | 나우피드'
    if collection:
        heading=collection['title']
        meta_title=heading+' | 나우피드'
    pic=SITE+('/images/og-'+items[0]['id']+'.png' if key else '/images/nowfeed-share-20261014.jpg')
    data={'@context':'https://schema.org','@type':'CollectionPage','name':heading,'url':SITE+page,
          'description':desc,'inLanguage':'ko-KR','breadcrumb':crumbs(root_crumb+([(title,page)] if key else [])),
          'mainEntity':{'@type':'ItemList','itemListElement':[]}}
    cards=[]
    for i,item in enumerate(items,1):
        if key:
            p=item
            name=p['title']
            href='/'+p['url']
            stamp=p['publishedAt'][:10].replace('-','.')
            cards.append(f'<a class="nf-tile" href="{href}">{thumb(p)}<div><small>{stamp}</small><h2>{esc(name)}</h2></div></a>')
        else:
            name=TOPICS[item][0]
            href=topic_url(item)
            cards.append(f'<a class="nf-tile" href="{href}">{thumb(groups[item][0])}<div><small>사연 {len(groups[item])}편</small><h2>{name} ↗</h2></div></a>')
        data['mainEntity']['itemListElement'].append({'@type':'ListItem','position':i,'name':name,'url':SITE+href})
    header=soup(str(home.header))
    header.select_one('.brand')['href']='/'
    for n in header.select('nav a'):
        if n['href'].startswith('#'):n['href']='/'+n['href']
        n.attrs.pop('class',None)
        if n['href']=='/topics/':n['class']='active'
    footer=soup(str(home.footer))
    footer.select_one('.brand')['href']='/'
    chips=''.join(f'<a href="{topic_url(k)}">{v[0]}</a>' for k,v in TOPICS.items() if k!=key)
    nav=f'<div class="topic-strip"><a href="/topics/">모든 주제</a>{chips}</div>' if key else ''
    if collection:
        nav='<div class="nf-crumb"><a href="/topics/">주제별 사연</a> / 사연 비교</div>'
        body=focus['render_cases'](collection,ids,polls,thumb)
        body+='<div class="nf-more">'+focus['shelf']([c for c in collections if c!=collection])+'</div>'
    else:
        relevant=[c for c in collections if not key or any(ids[x['id']]['topic']==key for x in c['items'])]
        body=focus['shelf'](relevant)+f'<div class="nf-tiles">{"".join(cards)}</div>'
    html=f"""<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{meta_title}</title><meta name="description" content="{desc}">
<link rel="canonical" href="{SITE+page}"><meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:title" content="{meta_title}"><meta property="og:description" content="{desc}">
<meta property="og:type" content="website"><meta property="og:image" content="{pic}"><meta property="og:url" content="{SITE+page}">
<meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="/css/home.css?v=20261114b">
<script type="application/ld+json">{encode(data)}</script>
</head><body class="home-page nf-topics">{header}
<main class="wrap">{nav if collection else ''}<h1>{esc(heading)}</h1><p>{esc(desc)}</p>{'' if collection else nav}{body}</main>{footer}</body></html>"""
    s=soup(html)
    if collection:s.head.append(s.new_tag('script',attrs={'defer':'','src':'/js/firebase-config.js'}))
    for n in home.select('head script'):
        if 'googletagmanager.com/' in n.get('src','') or "gtag('config'" in (n.string or ''):
            s.head.append(soup(str(n)).script)
    common(s)
    write(page.strip('/')+'/index.html',render(s))

topic_page()
for key in TOPICS: topic_page(key)
for c in collections:topic_page(collection=c)

def xml_file(path,root):
    ET.indent(root)
    write(path,'<?xml version="1.0" encoding="UTF-8"?>\n'+ET.tostring(root,encoding='unicode')+'\n')

site=ET.Element('urlset',xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
for url in ['/', '/about/', '/contact/', '/terms/', '/privacy/', '/topics/', *map(topic_url,TOPICS),*(topic_url(c['key']) for c in collections),*by_path]:
    node=ET.SubElement(site,'url')
    ET.SubElement(node,'loc').text=SITE+url
    if url in by_path: ET.SubElement(node,'lastmod').text=by_path[url]['updatedAt'][:10]
xml_file('sitemap.xml',site)

feed=ET.Element('rss',version='2.0',attrib={'xmlns:atom':'http://www.w3.org/2005/Atom'})
ch=ET.SubElement(feed,'channel')
ET.SubElement(ch,'title').text='나우피드 최신 사연'
ET.SubElement(ch,'link').text=SITE+'/'
ET.SubElement(ch,'description').text='직장, 결혼, 가족과 일상 속 고민을 읽고 투표하는 나우피드입니다.'
ET.SubElement(ch,'language').text='ko-KR'
ET.SubElement(ch,'atom:link',href=SITE+'/rss.xml',rel='self',type='application/rss+xml')
for p in posts[:20]:
    url=SITE+'/'+p['url']
    item=ET.SubElement(ch,'item')
    for tag,value in [('title',p['title']),('link',url),('guid',url),('category',TOPICS[p['topic']][0]),
                      ('pubDate',format_datetime(datetime.fromisoformat(p['publishedAt']))),('description',rss_body[url])]:
        ET.SubElement(item,tag).text=value
xml_file('rss.xml',feed)
# Keep the publisher's version and checksum protections for every staged file.
previous={f['path']:f for f in M['files']}
files=[]
for f in sorted(STAGE.rglob('*')):
    if not f.is_file():continue
    path=f.relative_to(STAGE).as_posix()
    base=digest(ROOT/path)
    if path in previous:assert previous[path]['base']==base, path
    prepared=digest(f)
    if base!=prepared:files.append(dict(path=path,base=base,prepared=prepared))
M['files']=files
(B/'manifest.json').write_text(json.dumps(M,ensure_ascii=False,indent=2),encoding='utf8')
print('Stories:',len(posts),'Topics:',len(groups),'Thumbnails built:',len(jobs),'Files:',len(files))

