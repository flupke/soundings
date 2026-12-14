---
title: Soundings
subtitle: Two notes from inside the ink
lang: en
cols: 3
theme: shadcn
template: sheet
mode: dark
---
## A Cinema {bare span=3}

```html
<section id="cinema" aria-label="Soundings film and scale">
  <video id="print" tabindex="0" controls playsinline loop preload="metadata" poster="Soundings.png" src="Soundings.mp4" aria-label="Soundings, a 72-second film with an original stereo score">
    <a href="Soundings.mp4">Watch Soundings</a>
  </video>
  <div id="lab">
    <div id="readout">
      <label for="magnify"><span>Magnification</span> <output id="scale" aria-live="off">1×</output><button type="button" id="surface" hidden title="Back to the surface (Home)" aria-label="Reset to the first world">↺</button></label>
      <span id="note" hidden></span>
      <div id="options">
        <button id="notes" type="button" aria-pressed="false" title="Toggle story notes (N)">Notes</button>
        <button id="half" type="button" aria-pressed="false" title="Half speed">½ speed</button>
        <button id="repeat" type="button" aria-pressed="true" title="Loop (L)">Loop</button>
      </div>
    </div>
    <div id="axis">
      <input type="range" id="magnify" min="0" max="12" step=".001" value="0" aria-label="Seek by magnification" title="Drag to travel by scale">
      <div id="stops" aria-label="Jump to a scale">
        <button type="button" data-z="0">1×</button>
        <button type="button" data-z="3">1,000×</button>
        <button type="button" data-z="6">1 million×</button>
        <button type="button" data-z="9">1 billion×</button>
        <button type="button" data-z="12">1 trillion×</button>
      </div>
    </div>
    <p id="unavailable" hidden>Open <a href="Soundings.mp4">Soundings.mp4</a> in a local video player. Keep it beside this page.</p>
  </div>
</section>
<style>
.am-sheet:has(#cinema){max-width: min(100vw, max(880px, calc((100svh - 195px)*1.77778 + 56px)));padding-block:18px 24px}
.am-sheet:has(#cinema) .am-head{display:flex;align-items:baseline;gap:12px 24px;flex-wrap:wrap;margin:0 0 12px;padding-right:0}
.am-sheet:has(#cinema) .am-head h1{font: italic 36px/1.1 Georgia,serif;letter-spacing:-.03em}
.am-sheet:has(#cinema) .am-head .am-sub{margin:0;letter-spacing:.02em}
body:has(#cinema) .am-toolbar,.am-sheet:has(#cinema) .am-panel-id{display:none}
.am-sheet:has(#cinema) .am-head:after{content:"4K   /   60 FPS   /   72 SEC";white-space:pre;margin-left:auto;color:var(--ink-2);font:11px/1 ui-monospace,monospace;letter-spacing:.13em}
.am-sheet:has(#cinema) .am-panel:not(.am-panel--bare){align-self:stretch}
.am-sheet:has(#cinema) .am-panel-head h2{font:italic 19px/1.35 Georgia,serif}
#readout button#surface{font:20px/1 system-ui;padding:0 6px}
#cinema{--signal:#e75336;color:var(--ink);font:14px/1.4 system-ui,sans-serif}
#cinema video{width:100%;display:block;aspect-ratio:16/9;background:#040609;object-fit:contain}
#cinema video:fullscreen{height:100vh;width:100vw}
#cinema video::cue{font-family:Georgia,serif;font-style:italic;color:#fcf4df;background:rgba(5,9,13,.74)}
#cinema [hidden]{display:none}
#cinema button,button.cue{padding:5px 0;cursor:pointer;background:transparent;color:var(--ink-2);border:0;font:inherit;text-align:inherit}
#cinema button:hover,button.cue:hover{color:var(--ink)}
#cinema :focus-visible,button.cue:focus-visible{outline:2px solid var(--signal,#e75336);outline-offset:3px}
#lab{padding:9px 3px 4px;box-sizing:border-box}
#readout{display:grid;grid-template-columns:1fr max-content 1fr;gap:1em;align-items:baseline;justify-content:space-between}
#options{grid-column:3;justify-self:end}
#readout label{display:flex;align-items:baseline;gap:12px}
#readout label span,#options button{text-transform:uppercase;letter-spacing:.1em;font-size:11px;font-weight:550;color:var(--ink-2)}
#scale{font:normal 16px/1.15 ui-monospace,monospace;font-variant-numeric:tabular-nums;color:var(--ink)}
#options{display:flex;gap:20px;align-items:center}
#options [aria-pressed]:before{display:inline-block;content:"";width:.47em;height:.47em;border-radius:100%;border:1px solid currentColor;margin:0 6px 1px 0}
#options [aria-pressed=true]:before{background:var(--signal);border-color:var(--signal)}
#options [aria-pressed=true]{color:var(--ink)}
#note{font:italic 16px/1.35 Georgia,serif;color:var(--ink);text-align:center}
#axis{--pos:0%;margin-top:5px}
#magnify{display:block;appearance:none;box-sizing:border-box;width:100%;height:26px;margin:0;border:0;padding:0;cursor:ew-resize;background:linear-gradient(to right,var(--signal) 0% var(--pos),var(--ink-3) var(--pos) 100%) 50% 50%/100% 1px no-repeat,repeating-linear-gradient(to right,var(--ink-3) 0px 1px,transparent 1px calc(100%/12)) 0% 50%/100% 7px no-repeat}
#magnify::-webkit-slider-thumb{appearance:none;width:9px;height:17px;border-radius:1px;background:var(--signal);cursor:ew-resize}
#magnify::-moz-range-thumb{width:9px;height:17px;border:0;border-radius:1px;background:var(--signal);cursor:ew-resize}
#stops{display:grid;grid-template-columns:repeat(4,1fr) 0;align-items:start}
#stops button{width:max-content;padding:0 0 5px;font:12px/1.6 ui-monospace,monospace;font-variant-numeric:tabular-nums;transform:translateX(-50%)}
#stops button:first-child{transform:none}
#stops button:last-child{transform:translateX(-100%)}
button.cue{color:var(--ink);text-decoration:underline;text-underline-offset:.28em;text-decoration-color:#e75336}
@media (max-width:1000px){
  .am-sheet:has(#cinema){width:100%}
  #readout{display:flex;flex-wrap:wrap;row-gap:5px}
  #note{order:3;flex:0 0 100%;min-height:1.55em}
  body:has(#cinema) .am-toolbar{display:none}
  #options{gap:13px}
}
@media(max-width:640px){
  .am-sheet:has(#cinema) .am-head{display:block}
  .am-sheet:has(#cinema) .am-head:after{display:none}
  #readout label span{display:none}
  #options button{letter-spacing:.02em;font-size:10px}
  #stops button{font-size:10px}
  #scale{font-size:13px}
  #options{gap:9px}
}
</style>
<script>
document.addEventListener('DOMContentLoaded',()=>{
  const el=id=>document.getElementById(id)
  const film=el('print'), axis=el('axis'), slide=el('magnify'), value=el('scale'), note=el('note')
  const stops=__Z__
  const story=__CUES__
  const fps=60, end=(stops.length-1)/fps
  const fmt=new Intl.NumberFormat('en-US',{maximumSignificantDigits:4})
  let scrubbing=false, painted=-1, nearEnd=false, manualUntil=0, laps=0, lastLoop=-Infinity
  const ticks=Array.from(document.querySelectorAll('#stops button'))
  const decimalLabels=ticks.map(button=>button.textContent)
  const narrow=window.matchMedia('(max-width:530px)')
  const exponent=order=>'10'+String(order).replace(/[0-9]/g,x=>'⁰¹²³⁴⁵⁶⁷⁸⁹'[x])
  function markScale(){
    ticks.forEach((button,index)=>{
      const power=12*laps+Number(button.dataset.z)
      button.textContent=laps||(narrow.matches&&index>0)?exponent(power)+'×':decimalLabels[index]
      button.setAttribute('aria-label','Seek to 10 to the power of '+power+' times magnification')
    })
    el('surface').hidden=laps===0
  }
  markScale()
  narrow.addEventListener('change',markScale)
  film.addEventListener('pointerdown',()=>{manualUntil=performance.now()+1500})
  film.addEventListener('pointerup',()=>{manualUntil=performance.now()+350})
  const display=sec=>{
    const f=Math.max(0,Math.min(stops.length-1,Math.floor(sec*fps+.0001)))
    if(f===painted)return
    const now=performance.now()
    if(nearEnd&&sec<.6&&film.loop&&!film.paused&&now>manualUntil&&now-lastLoop>2000){
      laps++
      lastLoop=now
      markScale()
    }
    nearEnd=sec>end-.6
    painted=f
    const z=stops[f], order=Math.floor(z)
    let pretty=fmt.format(Math.pow(10,z))+'×'
    if(laps)pretty=fmt.format(Math.pow(10,z-order))+' · '+exponent(order+12*laps)+'×'
    if(!scrubbing)slide.value=z
    axis.style.setProperty('--pos',(100*z/12)+'%')
    slide.setAttribute('aria-valuetext',pretty)
    value.textContent=pretty
    let line=''
    for(const cue of story){if(cue[0]>sec)break;line=cue[1]}
    if(note.textContent!==line)note.textContent=line
  }
  const go=sec=>{
    const t=Math.max(0,Math.min(end-1/fps,sec))
    nearEnd=false
    film.currentTime=t
    display(t)
  }
  el('surface').onclick=()=>{laps=0;painted=-1;markScale();go(0)}
  const jump=decade=>{
    let lo=0,hi=stops.length-1
    while(lo<hi){
      const i=Math.floor((lo+hi)/2)
      if(stops[i]<decade)lo=i+1
      else hi=i
    }
    const nearest=lo>0&&decade-stops[lo-1]<stops[lo]-decade?lo-1:lo
    go(nearest/fps)
  }
  slide.addEventListener('pointerdown',()=>{scrubbing=true})
  for(const name of ['pointerup','pointercancel','change','blur']){
    slide.addEventListener(name,()=>{scrubbing=false;painted=-1;display(film.currentTime)})
  }
  slide.addEventListener('input',()=>jump(+slide.value))
  document.querySelectorAll('#stops button').forEach(button=>button.addEventListener('click',()=>jump(+button.dataset.z)))
  const toggle=(id,change)=>{
    const button=el(id)
    button.onclick=()=>{
      const active=button.getAttribute('aria-pressed')!=='true'
      button.setAttribute('aria-pressed',String(active));change(active)
    }
  }
  // Use native timed text in full screen. In the page the words sit on
  // the ruler, keeping every part of the picture clear.
  let captions=null
  if('VTTCue' in window&&film.addTextTrack){
    captions=film.addTextTrack('subtitles','Story notes','en')
    captions.mode='hidden'
    story.forEach(([start,words],i)=>{
      if(words)captions.addCue(new VTTCue(start,story[i+1]?.[0]??end,words))
    })
    captions.mode='disabled'
  }
  let full=false,previous='disabled'
  function placeNotes(){
    const active=el('notes').getAttribute('aria-pressed')==='true'
    full=document.fullscreenElement===film||!!film.webkitDisplayingFullscreen
    previous=full&&active?'showing':'disabled'
    if(captions)captions.mode=previous
    note.hidden=!active||full
  }
  if(captions){
    document.addEventListener('fullscreenchange',placeNotes)
    film.addEventListener('webkitbeginfullscreen',placeNotes)
    film.addEventListener('webkitendfullscreen',placeNotes)
    film.textTracks.addEventListener('change',()=>{
      if(previous===captions.mode)return
      previous=captions.mode
      const enabled=captions.mode==='showing'
      el('notes').setAttribute('aria-pressed',String(enabled))
      note.hidden=true
    })
  }
  toggle('notes',placeNotes)
  toggle('half',on=>{film.playbackRate=on ? .5 : 1})
  toggle('repeat',on=>{film.loop=on})
  const listen=()=>film.paused?film.play().catch(()=>{}):film.pause()
  const keyframes=[6.05,30.49,34.4,51.58]
  document.querySelectorAll('#panel-B .am-tl-title').forEach((label,i)=>{
    const action=document.createElement('button')
    action.type='button';action.className='cue';action.textContent=label.textContent
    action.addEventListener('click',()=>{go(keyframes[i]);film.scrollIntoView({block:'center',behavior:'instant'})})
    label.replaceChildren(action)
  })
  document.addEventListener('keydown',event=>{
    if(event.ctrlKey||event.metaKey||event.altKey||event.defaultPrevented)return
    if(event.key===' '&&event.target.matches('button,input,video'))return
    if(['ArrowLeft','ArrowRight','Home','End'].includes(event.key))manualUntil=performance.now()+800
    if(event.key==='Home'&&event.target.matches('input'))return
    const key=event.key.toLowerCase()
    const actions={
      ' ':listen, n:()=>el('notes').click(), l:()=>el('repeat').click(),home:()=>el('surface').click(),
      m:()=>{film.muted=!film.muted},
      f:()=>{if(document.fullscreenElement)document.exitFullscreen();else if(film.requestFullscreen)film.requestFullscreen()},
      ',':()=>{film.pause();go((Math.round(film.currentTime*fps)-1)/fps)},
      '.':()=>{film.pause();go((Math.round(film.currentTime*fps)+1)/fps)}
    }
    if(Object.hasOwn(actions,key)){event.preventDefault();actions[key]()}
  })
  const fail=()=>{el('unavailable').hidden=false}
  film.addEventListener('error',fail)
  if(film.error)fail()
  for(const type of ['loadedmetadata','seeked','pause','ended'])film.addEventListener(type,()=>display(film.currentTime))
  if(!film.requestVideoFrameCallback)film.addEventListener('timeupdate',()=>display(film.currentTime))
  display(0)
  if(film.requestVideoFrameCallback){
    const show=(now,frame)=>{
      if(!film.seeking&&!film.paused)display(frame.mediaTime)
      film.requestVideoFrameCallback(show)
    }
    film.requestVideoFrameCallback(show)
  }
})
</script>
```

## B Listen for the fifth {span=2}

```timeline
00:06 | The call | Two notes rise.
00:31 | The pause | One last thread.
00:35 | Contact | The lines touch.
00:52 | The echo | Who calls now?
```

## C Follow the thread

Drag the red mark to seek by scale. Each tick takes you ten times deeper. The counter keeps climbing on each loop.

Press **N** for story notes, including in full screen (**F**). Use **comma** and **period** to step through frames.
