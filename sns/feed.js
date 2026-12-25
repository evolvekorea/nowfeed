(()=>{
 const $=s=>document.querySelector(s), list=$('.grid'), input=$('input'),buttons=[...document.querySelectorAll('.topics button')];
 const cards=[...list.querySelectorAll('article')], now=Date.now();
 const priority=c=>{const ts=Date.parse(c.dataset.at);return ts<=now?-ts:ts};
 cards.sort((a,b)=>priority(a)-priority(b)).forEach(c=>list.append(c));
 const normalize=s=>s.replace(/[\s#]/g,'').toLowerCase();
 function filter(){
   let count=0;
   const q=normalize(input.value),t=$('[aria-pressed=true]').textContent;
   for(const c of cards){
    const match=/^\d{1,3}$/.test(q)?Number(q)===Number(c.dataset.no):normalize(c.dataset.words+c.textContent).includes(q);
    c.hidden=!match||(t!=='전체'&&t!==c.dataset.topic);
    if(!c.hidden)count++;
   }
   $('output').textContent=count+'편';$('.empty').hidden=!!count;
 }
 function select(b){buttons.forEach(el=>el.setAttribute('aria-pressed',String(el===b)));filter()}
 buttons.forEach(b=>b.addEventListener('click',()=>select(b)));
 input.addEventListener('input',()=>{if(input.value)select(buttons[0]);else filter()});
 $('.empty button').onclick=()=>{input.value='';select(buttons[0]);input.focus()};
 $('label').hidden=$('.tools').hidden=false;
 const params=new URLSearchParams(location.search),episode=params.get('ep');
 if(episode&&cards.some(c=>c.dataset.no===episode))input.value=episode;
 filter();
 list.addEventListener('click',e=>{
  const c=e.target.closest('article');if(!c)return;
  const source=params.get('utm_source');
  if(typeof window.gtag==='function')window.gtag('event','sns_story_open',{episode:c.dataset.no,story_id:c.dataset.id,profile_source:['instagram','youtube','twitter','x','threads'].includes(source)?source:'other'});
 });
})();
