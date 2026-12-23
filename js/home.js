(() => {
  const grid=document.querySelector('#story-grid');
  const latest=document.querySelector('#latest-stories');
  if(!grid)return;
  const search=document.querySelector('#search');
  let category='전체';
  const topic=p=>p.category?.startsWith('연애')?'연애':p.category?.startsWith('결혼')?'결혼·가족':'일상·고민';
  function filter() {
    const q=search.value.trim().toLowerCase().replace(/\s+/g, "");
    let count=0;
    [...grid.children].forEach(card=>{
      const match=(category==='전체'||card.dataset.topic===category)&&`${card.textContent} ${card.dataset.summary}`.toLowerCase().replace(/\s+/g, "").includes(q);
      card.hidden=!match;if(match)count++;
    });
    document.querySelector('#count').textContent=count;
    document.querySelector('#empty').hidden=count>0;
    document.querySelector('.list-end').hidden=category!=='전체'||!!q;
  }
  search.addEventListener('input',filter);
  document.querySelectorAll('[data-filter]').forEach(button=>button.addEventListener('click',()=>{
    category=button.dataset.filter;
    document.querySelectorAll('[data-filter]').forEach(other=>{other.classList.toggle('selected',other===button);other.setAttribute('aria-pressed',String(other===button));});
    filter();
  }));
  const element=(tag,text,className)=>{const el=document.createElement(tag);el.textContent=text;if(className)el.className=className;return el;};
  function storyImage(post, loading='lazy') {
    const image=element('img','');
    image.src=post.thumbnail || '/images/og-'+post.id+'.png';
    image.alt='';
    image.loading=loading;
    image.addEventListener('error',()=>{image.src='/images/og-'+post.id+'.png';},{once:true});
    return image;
  }

  function latestCard(post, index) {
    const card=element('article','','hot-card');
    const link=element('a','');
    link.href='/'+post.url;

    const cover=element('div','','cover');
    cover.append(storyImage(post,index===0?'eager':'lazy'));

    const meta=element('div','','latest-meta');
    const date=element('time',post.publishedAt.slice(0,10).replaceAll('-','.'));
    date.dateTime=post.publishedAt;
    meta.append(element('span',topic(post),'tag'),date);

    const copy=element('div','','hot-copy');
    const read=element('span','사연 읽기 ','read');
    const arrow=element('b','↗');
    arrow.setAttribute('aria-hidden','true');
    read.append(arrow);
    const stats=element('div','','story-stats');
    stats.dataset.communityId=post.communityId||post.id;
    copy.append(meta,element('h3',post.title),stats,read);
    link.append(cover,copy);
    card.append(link);
    return card;
  }

  function storyCard(post) {
    const a=element('a','','story');a.href='/'+post.url;a.dataset.topic=topic(post);a.dataset.summary=post.summary||'';
    const body=element('div','');
    const date=element('small',post.publishedAt.slice(0,10).replaceAll('-','.'));
    date.append(element('span','사연 읽기 ↗'));
    const stats=element('div','','story-stats');
    stats.dataset.communityId=post.communityId||post.id;
    body.append(element('span',topic(post),'tag'),element('h3',post.title),date,stats);
    a.append(body,storyImage(post));return a;
  }
  // Both story sections keep their server-rendered links if fetching fails.
  async function refreshStories() {
    try{
      const response=await fetch('/data/posts.json',{cache:'no-cache',signal:AbortSignal.timeout(10_000)});
      if(!response.ok)throw new Error('Posts unavailable');
      const data=await response.json();
      if(!Array.isArray(data))return;
      const posts=data.filter(p=>p&&typeof p.id==='string'&&/^[a-z0-9-]+$/.test(p.id)&&!p.id.endsWith('-preview')&&typeof p.url==='string'&&/^articles\/[a-zA-Z0-9/_-]+\/$/.test(p.url)&&typeof p.title==='string'&&typeof p.publishedAt==='string'&&Number.isFinite(Date.parse(p.publishedAt)))
        .sort((a,b)=>Date.parse(b.publishedAt)-Date.parse(a.publishedAt));
      if(!posts.length)return;
      latest?.replaceChildren(...posts.slice(0,3).map(latestCard));
      grid.replaceChildren(...posts.map(storyCard));
      filter();
      loadCommunityStats();
    }catch{/* Preserve the server-rendered stories. */}
  }
  async function loadCommunityStats() {
    try {
      const version='12.17.1';
      const [{initializeApp,getApp,getApps},firestore]=await Promise.all([
        import(`https://www.gstatic.com/firebasejs/${version}/firebase-app.js`),
        import(`https://www.gstatic.com/firebasejs/${version}/firebase-firestore.js`)
      ]);
      const app=getApps().length?getApp():initializeApp(window.NOWFEED_FIREBASE_CONFIG);
      const db=firestore.getFirestore(app);
      const loaded=new Set();
      async function showStats(id){
        if(loaded.has(id))return;
        loaded.add(id);

        if(!/^[a-z0-9-]+$/.test(id))return;
        const [comments,poll]=await Promise.allSettled([
          firestore.getCountFromServer(firestore.collection(db,'stories',id,'comments')),
          firestore.getDoc(firestore.doc(db,'polls',id))
        ]);
        const pieces=[];
        if(comments.status==='fulfilled')pieces.push(`댓글 ${comments.value.data().count}`);
        if(poll.status==='fulfilled') {
          const counts=poll.value.data()?.counts||{};
          const a=Number(counts.positive)||0,b=Number(counts.negative)||0,total=a+b;
          if(total>0){const percent=Math.round(a*100/total);pieces.push(`투표 ${total} · A ${percent}% / B ${100-percent}%`);}
          else pieces.push('투표 0');
        }
        if(pieces.length)document.querySelectorAll('.story-stats').forEach(el=>{
          if(el.dataset.communityId===id)el.textContent=pieces.join(' · ');
        });
      }
      const stats=document.querySelectorAll('.story-stats[data-community-id]');
      if(!('IntersectionObserver' in window)) {
        for(const node of stats)showStats(node.dataset.communityId);
        return;
      }
      const observer=new IntersectionObserver(entries=>{
        for(const entry of entries)if(entry.isIntersecting){
          observer.unobserve(entry.target);
          showStats(entry.target.querySelector('.story-stats').dataset.communityId);
        }
      },{rootMargin:'300px'});
      for(const el of stats)observer.observe(el.closest('a'));
    } catch {/* Leave counts hidden if the service is unavailable. */}
  }
  refreshStories();
})();
