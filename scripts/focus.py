"""Curated comparisons and related stories. All IDs are permanent article IDs."""
from collections import Counter
from html import escape as esc
import re

TERMS = {
 'carpool-cost':r'카풀비|카풀.{0,12}만 원|야근.{0,6}택시비',
 'lunch-menu':r'(회사|직장|동료).{0,10}점심.{0,14}(메뉴|먹|도시락|반찬)',
 'inlaw-visits':r'시댁 방문|신혼집에 오는 시어머니|시댁.{0,7}격주',
 'wedding-attendance':r'결혼식.{0,12}(겹|불참|참석|못 온)|청첩장.{0,14}가야',
 'cafe-rules':r'카페.{0,15}(외부 음식|1인 1메뉴|혼자|자리)',
 'holiday-visits':r'(설날|추석|명절).{0,18}(친정|시댁|방문|여행)'
}
PAIRS = ['층간소음','반려견','택시비','카풀','부케','퇴사','야근','신혼집','용돈','화장실','떡값','키오스크','팁','쿠폰','시럽','청첩장','시어머니','부부','부모님','식비','택배','장례','안부','단골','점심','도시락','빨래','집안일','생신','생일','음료','커피','결혼식','신입','면접','반찬','카페','택시','주문','동창','친구','시누이','케이크','버스','지하철','카톡','예비','전화','여행','과수원','외부 음식','출퇴근','퇴근','배달','친정','연락','거절','시댁','방문','명절','가족','설거지','혼자','금액','선물','회식']
# Specific phrases can bridge subject boundaries without linking all family or office stories.
CROSS=('카풀','층간소음','반려견','집안일','안부 전화','퇴근길','청첩장','입주청소','도시락','외부 음식','시댁 방문','생신상','택시비','결혼식 불참','빨래','집들이','택배','생일상')
def connected(p,q):
    return any(x in p['title'] and x in q['title'] for x in CROSS)

def prepare(posts, collections):
    ids={p['id']:p for p in posts}
    membership={k:[] for k in ids}
    for c in collections:
        seen=set()
        for row in c['items']:
            assert row['id'] in ids and row['id'] not in seen
            seen.add(row['id'])
        for p in posts:
            if p['id'] not in seen and re.search(TERMS[c['key']],p['title']):
                c['items'].append(dict(id=p['id'],label='함께 읽기',context=p['summary']))
        for row in c['items']:
            membership[row['id']].append(c)
    tags={}
    for i,p in ids.items():
        txt=p['title']+' '+p['summary']
        tags[i]={x for x in PAIRS if x in txt}
    recommendations={}
    degree=Counter()
    for i,p in ids.items():
        same={row['id'] for c in membership[i] for row in c['items']}
        def score(j):
            shared=tags[i]&tags[j]
            return (j in same,connected(p,ids[j]),ids[j]['topic']==p['topic'],len(shared),sum(x in p['title'] and x in ids[j]['title'] for x in shared),-degree[j])
        preferred=[j for j in ids if j!=i and (j in same or ids[j]['topic']==p['topic'] or connected(p,ids[j]))]
        ordered=sorted(preferred,key=score,reverse=True)
        recommendations[i]=ordered[:3]
        degree.update(recommendations[i])
    # Fill a weak third slot when a story has no incoming links from peers.
    for i in ids:
        if degree[i]:continue
        possible=[j for j in ids if j!=i and ids[j]['topic']==ids[i]['topic'] and degree[recommendations[j][-1]]>1 and not set(c["key"] for c in membership[j]).intersection(c["key"] for c in membership[recommendations[j][-1]])]
        if possible:
            j=max(possible,key=lambda j:len(tags[i]&tags[j]))
            degree[recommendations[j][-1]]-=1
            recommendations[j][-1]=i
            degree[i]+=1
    return membership,{i:[ids[j] for j in js] for i,js in recommendations.items()}

def shelf(collections):
    if not collections:return ''
    cards=''.join(f'<a href="/topics/{c["key"]}/">{esc(c["label"])} <span>↗</span></a>' for c in collections)
    return '<div class="nf-guides" aria-label="상황별 사연 비교"><strong>사연 비교</strong>'+cards+'</div>'

def render_cases(c,ids,polls,thumb):
    rows=[]
    for i,case in enumerate(c['items'],1):
        p=ids[case['id']]
        question,choices=polls[p['id']]
        uid=esc(p.get('communityId',p['id']))
        a,b=map(esc,choices)
        href='/'+p['url']
        rows.append(f"""<article class="nf-case">
        <a class="nf-lead" href="{href}">{thumb(p)}<span>{i:02d} · {esc(case['label'])}</span></a>
        <div class="nf-details"><h2><a href="{href}">{esc(p['title'])}</a></h2>
        <p>{esc(case['context'])}</p>
        <div class="nf-compare" data-poll="{uid}"><h3>{esc(question)}</h3>
        <div><b>A</b>{a}<span></span></div><div><b>B</b>{b}<span></span></div>
        <small hidden></small></div>
        <a class="nf-read" href="{href}">사연 읽고 투표하기 ↗</a></div></article>""")
    return '<div class="nf-cases">'+''.join(rows)+'</div>'
