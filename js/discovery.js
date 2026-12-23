(() => {
  // Do not send a ballot choice, comment, typed query or account identifier.
  function track(name, fields={}) {
    try {
      if(typeof window.gtag==='function') window.gtag('event',name,{
        ...fields, story_id:document.body.dataset.storyId || undefined
      });
    } catch { /* analytics must not interrupt reading */ }
  }
  document.addEventListener('nf-vote-saved',()=>track('story_vote_saved'));
  document.addEventListener('nf-comment-saved',()=>track('story_comment_saved'));
  document.addEventListener('click',event=>{
    const a=event.target.closest('a[href]');
    if(!a || a.origin!==location.origin)return;
    const item=a.pathname.split('/').filter(Boolean).pop();
    if(a.closest('.nf-row')) track('related_story_click',{next_story:item});
    else if(a.closest('.nf-case,.nf-tile') && a.pathname.startsWith('/articles/'))
      track('topic_story_click',{next_story:item});
    else if(a.closest('.nf-guides,.nf-jump,.nf-tiles,.topic-strip')) track('topic_open',{topic_key:item});
  });
  const cards=[...document.querySelectorAll('.nf-compare[data-poll]')];
  if(!cards.length)return;
  async function totals(){
    const base='https://www.gstatic.com/firebasejs/12.17.1/';
    const [sdk,dbSdk]=await Promise.all([import(base+'firebase-app.js'),import(base+'firebase-firestore.js')]);
    const app=sdk.getApps().length?sdk.getApp():sdk.initializeApp(window.NOWFEED_FIREBASE_CONFIG);
    const db=dbSdk.getFirestore(app);
    await Promise.allSettled(cards.map(async card=>{
      if(!/^[a-z0-9-]+$/.test(card.dataset.poll))return;
      const result=await dbSdk.getDocFromServer(dbSdk.doc(db,'polls',card.dataset.poll));
      const data=result.data()?.counts;
      if(!data)return;
      const {positive:a,negative:b}=data;
      if(![a,b].every(n=>Number.isSafeInteger(n)&&n>=0)||a+b<1)return;
      const percent=Math.round(100*a/(a+b));
      card.querySelectorAll('span').forEach((el,index)=>{
        el.textContent=(index?100-percent:percent)+'%';
      });
      const note=card.querySelector('small');
      note.textContent=(a+b).toLocaleString('ko-KR')+'명 참여 · 이 사연의 투표 결과';
      note.hidden=false;
    }));
  }
  window.addEventListener('DOMContentLoaded',()=>totals().catch(()=>{}),{once:true});
})();
