'use strict';
(() => {
  const intro=document.getElementById('anth-intro');
  if(!intro||typeof intro.showModal!=='function')return;
  const frames=Array.from(intro.querySelectorAll('.intro-frame'));
  const back=document.getElementById('intro-back'),next=document.getElementById('intro-next');
  const skip=document.getElementById('intro-skip'),step=document.getElementById('intro-step');
  const opener=document.getElementById('watch-intro');
  const seen='anthronomics.intro.v1.seen';
  let index=0,origin=null,point=null;
  const remember=()=>{try{localStorage.setItem(seen,'yes')}catch{}};
  const previouslySeen=()=>{try{return localStorage.getItem(seen)==='yes'}catch{return false}};
  function show(i,focus){
    index=Math.max(0,Math.min(frames.length-1,i));
    for(const [j,f] of frames.entries())f.hidden=j!==index;
    const current=frames[index],title=current.querySelector('h1');
    step.textContent='Slide '+(index+1)+' of '+frames.length;
    back.disabled=index===0;
    next.textContent=index===frames.length-1?'Enter Anthronomics':'Next →';
    if(focus)title.focus({preventScroll:true});
    const following=frames[index+1]?.querySelector('img');
    if(following)following.loading='eager';
    intro.scrollTop=0;
  }
  function open(from){
    if(intro.open)return;
    origin=from;
    show(0,false);
    intro.showModal();
    document.body.classList.add('anth-intro-open');
    show(0,true);
  }
  function close(){if(intro.open)intro.close();}
  next.onclick=()=>index===frames.length-1?close():show(index+1,true);
  back.onclick=()=>show(index-1,true);skip.onclick=close;
  intro.addEventListener('close',()=>{
    remember();document.body.classList.remove('anth-intro-open');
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
  if(opener){opener.hidden=false;opener.addEventListener('click',()=>open(opener));}
  const force=new URLSearchParams(location.search).get('intro')==='1';
  if(force||(!location.hash&&!previouslySeen()))open(null);
})();
