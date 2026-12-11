'use strict';
(() => {
  const intro=document.getElementById('anth-intro');
  if(!intro||typeof intro.showModal!=='function')return;
  const frames=Array.from(intro.querySelectorAll('.intro-frame'));
  const back=document.getElementById('intro-back'),next=document.getElementById('intro-next');
  const skip=document.getElementById('intro-skip'),step=document.getElementById('intro-step');
  const opener=document.getElementById('watch-intro'),play=document.getElementById('intro-play');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const seen='anthronomics.intro.v1.seen',interval=11000;
  let index=0,origin=null,point=null,rotating=false,timer=0;
  const remember=()=>{try{localStorage.setItem(seen,'yes')}catch{}};
  const previouslySeen=()=>{try{return localStorage.getItem(seen)==='yes'}catch{return false}};
  function syncPlay(){
    play.textContent=rotating?'Pause':'Play';
    play.setAttribute('aria-label',rotating?'Pause carousel':'Play carousel');
    step.setAttribute('aria-live',rotating?'off':'polite');
  }
  function schedule(){
    clearTimeout(timer);
    if(rotating&&intro.open&&!document.hidden&&index<frames.length-1)
      timer=setTimeout(()=>show(index+1,false),interval);
  }
  function setRotating(value){rotating=value;syncPlay();schedule();}
  function show(i,focus){
    index=Math.max(0,Math.min(frames.length-1,i));
    for(const [j,f] of frames.entries()){f.hidden=j!==index;f.classList.remove('intro-enter');}
    const current=frames[index],title=current.querySelector('h1');
    // Commit the visible state first so the stagger starts from zero on each slide.
    void current.offsetWidth;
    current.classList.add('intro-enter');
    step.textContent='Slide '+(index+1)+' of '+frames.length;
    back.disabled=index===0;
    next.textContent=index===frames.length-1?'Enter Anthronomics':'Next →';
    if(index===frames.length-1)rotating=false;
    if(focus)title.focus({preventScroll:true});
    const following=frames[index+1]?.querySelector('img');
    if(following)following.loading='eager';
    intro.scrollTop=0;syncPlay();schedule();
  }
  function open(from){
    if(intro.open)return;
    origin=from;
    intro.showModal();
    document.body.classList.add('anth-intro-open');
    rotating=!reduced.matches;
    show(0,true);
  }
  function close(){if(intro.open)intro.close();}
  next.onclick=()=>index===frames.length-1?close():show(index+1,true);
  back.onclick=()=>show(index-1,true);skip.onclick=close;
  play.onclick=()=>{
    if(rotating){setRotating(false);return;}
    rotating=true;
    if(index===frames.length-1)show(0,false);else{syncPlay();schedule();}
  };
  intro.addEventListener('close',()=>{
    setRotating(false);remember();document.body.classList.remove('anth-intro-open');
    const landing=origin||document.getElementById('main');
    if(landing){if(!origin)landing.tabIndex=-1;landing.focus({preventScroll:true});}
    if(!origin)window.scrollTo(0,0);
  });
  intro.addEventListener('keydown',e=>{
    if(e.key==='ArrowRight'&&index<frames.length-1){e.preventDefault();show(index+1,true);}
    if(e.key==='ArrowLeft'&&index>0){e.preventDefault();show(index-1,true);}
  });
  for(const zone of intro.querySelectorAll('.intro-stage')){
    zone.addEventListener('pointerdown',e=>{if(e.pointerType==='touch')point=[e.clientX,e.clientY]});
    zone.addEventListener('pointercancel',()=>{point=null});
    zone.addEventListener('pointerup',e=>{
      if(!point)return;
      const dx=e.clientX-point[0],dy=e.clientY-point[1];point=null;
      if(Math.abs(dx)>52&&Math.abs(dx)>Math.abs(dy)*1.3){
        const j=index+(dx<0?1:-1);
        if(j>=0&&j<frames.length)show(j,true);
      }
    });
  }
  document.addEventListener('visibilitychange',schedule);
  reduced.addEventListener('change',e=>{if(e.matches)setRotating(false);});
  if(opener){opener.hidden=false;opener.addEventListener('click',()=>open(opener));}
  const force=new URLSearchParams(location.search).get('intro')==='1';
  if(force||(!location.hash&&!previouslySeen()))open(null);
})();
