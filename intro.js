'use strict';
(() => {
  const intro=document.getElementById('anth-intro');
  if(!intro||typeof intro.showModal!=='function')return;
  const frames=Array.from(intro.querySelectorAll('.intro-frame'));
  const back=document.getElementById('intro-back'),next=document.getElementById('intro-next');
  const skip=document.getElementById('intro-skip'),step=document.getElementById('intro-step');
  const opener=document.getElementById('watch-intro'),play=document.getElementById('intro-play');
  const motion=document.getElementById('intro-motion');
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const interval=11000;
  let index=0,origin=null,point=null,rotating=false,timer=0,overrideMotion=false,entrances=[];
  function syncPlay(){
    play.textContent=rotating?'Pause':'Play';
    play.setAttribute('aria-label',rotating?'Pause carousel':'Play carousel');
    step.setAttribute('aria-live',rotating?'off':'polite');
  }
  function syncMotion(){
    motion.hidden=!reduced.matches;
    motion.textContent=overrideMotion?'Stop text motion':'Animate text';
    motion.setAttribute('aria-pressed',String(overrideMotion));
  }
  function animateText(frame){
    entrances.forEach(a=>a.cancel());entrances=[];
    if((reduced.matches&&!overrideMotion)||typeof frame.animate!=='function')return;
    for(const [el,delay,duration,distance] of [
      [frame.querySelector('h1'),230,1680,32],
      [frame.querySelector('.intro-body'),1090,1630,25]
    ]){
      entrances.push(el.animate(
        [{opacity:0,transform:'translateX('+distance+'px)'},{opacity:1,transform:'translateX(0px)'}],
        {delay,duration,easing:'cubic-bezier(.34,.12,.37,1)',fill:'backwards'}
      ));
    }
  }
  function schedule(){
    clearTimeout(timer);
    if(rotating&&intro.open&&!document.hidden&&index<frames.length-1)
      timer=setTimeout(()=>show(index+1,false),interval);
  }
  function setRotating(value){rotating=value;syncPlay();schedule();}
  function show(i,focus){
    index=Math.max(0,Math.min(frames.length-1,i));
    for(const [j,f] of frames.entries())f.hidden=j!==index;
    const current=frames[index],title=current.querySelector('h1');
    animateText(current);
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
    syncMotion();show(0,true);
  }
  function close(){if(intro.open)intro.close();}
  next.onclick=()=>index===frames.length-1?close():show(index+1,true);
  back.onclick=()=>show(index-1,true);skip.onclick=close;
  play.onclick=()=>{
    if(rotating){setRotating(false);return;}
    rotating=true;
    if(index===frames.length-1)show(0,false);else{syncPlay();schedule();}
  };
  motion.onclick=()=>{overrideMotion=!overrideMotion;syncMotion();animateText(frames[index]);};
  intro.addEventListener('close',()=>{
    entrances.forEach(a=>a.cancel());entrances=[];
    setRotating(false);document.body.classList.remove('anth-intro-open');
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
  reduced.addEventListener('change',e=>{overrideMotion=false;syncMotion();if(e.matches)setRotating(false);if(intro.open)animateText(frames[index]);});
  if(opener){opener.hidden=false;opener.addEventListener('click',()=>open(opener));}
  const force=new URLSearchParams(location.search).get('intro')==='1';
  if(force||!location.hash)open(null);
})();
