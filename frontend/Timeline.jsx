import React,{useState,useEffect,useLayoutEffect,useRef} from 'react'
import Mapping from './Mapping'
import {colors,clock,date,layout,severity,filterEvents} from './timeline'

function Board({item,data}){
  const [user,setUser]=useState(''),[ip,setIp]=useState('')
  const [zoom,setZoom]=useState(1),[size,resize]=useState(560)
  const [pick,select]=useState(null)
  const viewport=useRef(null),drag=useRef(null)
  const events=item.events
  const shown=filterEvents(events,item.account,user,ip)
  const active=shown.find(e=>e.id===pick)||shown[0]
  const width=Math.max(160,size)*zoom
  const {lanes,ticks,scale,height}=layout(events,shown,width)
  const first=new Date(events[0].time),last=new Date(events.at(-1).time)
  const numbers=new Map(events.map((e,i)=>[e.id,i+1]))
  useLayoutEffect(()=>{
    const observer=new ResizeObserver(([r])=>resize(Math.floor(r.contentRect.width)))
    observer.observe(viewport.current)
    return ()=>observer.disconnect()
  },[])
  useLayoutEffect(()=>{
    const el=viewport.current
    el.scrollLeft=active?scale(new Date(active.time))-size/2:0
  },[active?.id,size,zoom])
  function reset(){
    setUser('');setIp('');setZoom(1);select(null);viewport.current.scrollLeft=0
  }
  function start(e){
    if(e.pointerType==='touch'||e.target.closest('button')||e.button!==0)return
    drag.current={x:e.clientX,left:viewport.current.scrollLeft}
    e.currentTarget.setPointerCapture(e.pointerId)
  }
  const duration=Number(((last-first)/60000).toFixed(2))
  return <>
    <div className="timeline-card banner flex flex-wrap gap-4 items-center justify-between p-5">
      <div><p className="text-teal-300 text-xs font-semibold tracking-widest">INCIDENT #{item.id} · {date(first)} UTC</p>
        <h2 className="text-xl font-semibold my-1 break-all">{item.host} / {item.account}</h2>
        <p className="text-slate-300 text-sm">{clock(first)} – {date(first)!==date(last)&&date(last)} {clock(last)} UTC · {duration} min · {lanes.length} sources</p>
      </div>
      <div className="flex gap-6">
        <div><div className="text-xs text-slate-400">Events shown</div><strong className="text-2xl">{shown.length} / {events.length}</strong></div>
        <div><div className="text-xs text-slate-400">Incident risk</div><strong className="text-xl" style={{color:colors[item.severity]||'#88d8ff'}}>{item.severity} {item.risk}/100</strong></div>
      </div>
    </div>
    <div className="timeline-card my-4">
      <div className="flex flex-wrap items-end gap-3 p-4">
        <label>Account<input placeholder="Search account" value={user} onChange={e=>setUser(e.target.value)}/></label>
        <label>IP address<select value={ip} onChange={e=>setIp(e.target.value)}>
          <option value="">All IP addresses</option>
          {[...new Set(events.map(e=>e.ip))].map(v=><option key={v||'missing'} value={v||'missing'}>{v||'No IP recorded'}</option>)}
        </select></label>
        <div className="flex gap-2 items-center ml-auto">
          <button aria-label="Zoom out" disabled={zoom===1} onClick={()=>setZoom(zoom/2)}>−</button>
          <span className="text-sm w-9 text-center">{zoom}×</span>
          <button aria-label="Zoom in" disabled={zoom>=32} onClick={()=>setZoom(zoom*2)}>+</button>
          <button onClick={reset}>Reset</button>
        </div>
      </div>
      <div className="flex border-y border-slate-700">
        <div className="shrink-0 text-xs text-slate-300 border-r border-slate-700">
          <div className="h-[42px] grid place-items-center text-slate-400">UTC</div>
          {lanes.map(l=><div key={l.source} className="border-t border-slate-700 flex items-center px-2 sm:px-4" style={{height:l.height}}>{l.source}</div>)}
        </div>
        <div ref={viewport} className="flex-1 min-w-0 overflow-x-auto" onPointerDown={start}
          onPointerMove={e=>{if(drag.current)viewport.current.scrollLeft=drag.current.left+drag.current.x-e.clientX}}
          onLostPointerCapture={()=>drag.current=null} onPointerUp={()=>drag.current=null}>
          <div style={{width,height,cursor:zoom>1?'grab':'default'}} className="relative select-none">
            <svg width={width} height={height} aria-hidden="true">
              {ticks.map(t=><g key={+t} transform={'translate('+scale(t)+',0)'}>
                <text textAnchor="middle" y="26" fill="#a4b7ca" fontSize="11">{clock(t)}</text>
                <line y1="42" y2={height} stroke="#2b3d51" strokeDasharray="3 4"/>
              </g>)}
              {lanes.map(l=><g key={l.source}>
                <path d={'M0 '+l.top+' H'+width} stroke="#304054"/>
                <path d={'M0 '+(l.top+l.height/2)+' H'+width} stroke="#364960"/>
              </g>)}
              {active&&<line x1={scale(new Date(active.time))} x2={scale(new Date(active.time))} y1="42" y2={height} stroke="#5eead4" strokeDasharray="5 4"/>}
            </svg>
            {lanes.flatMap(l=>l.dots.map(({e,x,y})=><button key={e.id} className="event-dot" style={{left:x,top:y,background:colors[severity(e)]}}
              aria-pressed={e.id===active?.id} onClick={()=>select(e.id)}
              title={clock(new Date(e.time))+' · '+e.activity+' · '+severity(e)}
              aria-label={clock(new Date(e.time))+' '+e.activity+' '+severity(e)}>{numbers.get(e.id)}</button>))}
          </div>
        </div>
      </div>
      <div className="flex flex-wrap gap-3 p-4 text-xs text-slate-300">
        {Object.entries(colors).filter(([k])=>events.some(e=>severity(e)===k)).map(([k,c])=><span key={k}><span style={{color:c}}>●</span> {k}</span>)}
        <span className="ml-auto">Select a marker · Zoom in and drag to pan</span>
      </div>
    </div>
    {!active?<p role="status">No events match. Reset to show all events.</p>:
      <div className="grid gap-4 md:grid-cols-[2fr_3fr]">
        <div className="timeline-card p-3 max-h-[560px] overflow-auto">
          <h3 className="font-semibold p-2">Event sequence</h3>
          {shown.map(e=><button className="sequence" key={e.id} aria-pressed={active.id===e.id} onClick={()=>select(e.id)}>
            <span style={{color:colors[severity(e)]}}>#{numbers.get(e.id)}</span> {clock(new Date(e.time))} · {e.source}
            <strong className="block text-sm">{e.activity}</strong>
          </button>)}
        </div>
        <div className="timeline-card p-5 min-w-0 break-words">
          <div className="text-xs tracking-wide text-slate-300">EVENT #{active.id} · <span style={{color:colors[severity(active)]}}>{severity(active)}</span></div>
          <h3 className="text-lg font-semibold my-1">{active.activity}</h3>
          <p className="text-sm text-teal-200">{active.reason}</p>
          <dl className="my-4 grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
            {Object.entries({'Original time':active.original||active.time,'IP address':active.ip||'Not recorded',Evidence:'#'+active.evidence+' · '+active.file+' · Record '+active.row,'SHA-256':active.sha256||'Restart with Phase-06-Interactive-Timeline.ps1'}).map(([k,v])=><React.Fragment key={k}><dt className="text-slate-400">{k}</dt><dd className="break-all">{v}</dd></React.Fragment>)}
          </dl>
          {active.wazuh&&<div className="text-sm text-teal-200">Wazuh agent {active.wazuh.agent_id} / Rule {active.wazuh.rule_id} / Level {active.wazuh.level}<p>{active.wazuh.description}</p></div>}
          {active.attack&&<Mapping key={active.id} event={active} caseId={item.id} catalog={data.techniques} ruleset={data.ruleset}/>}
        </div>
      </div>}
  </>
}

export default function Timeline(){
  const [data,setData]=useState(null),[index,choose]=useState(0),[offset,page]=useState(0)
  const [error,fail]=useState(false),[version,refresh]=useState(0)
  useEffect(()=>{
    const ctrl=new AbortController()
    setData(null);fail(false);choose(0)
    fetch('/api/incidents?offset='+offset,{signal:ctrl.signal,cache:'no-store'})
      .then(r=>{if(!r.ok)throw Error();return r.json()})
      .then(setData).catch(()=>{if(!ctrl.signal.aborted)fail(true)})
    return ()=>ctrl.abort()
  },[offset,version])
  const item=data?.items[index]
  return <section className="timeline py-7">
    <div className="flex gap-3 flex-wrap items-center justify-between mb-5">
      <h1 className="text-3xl font-semibold">Attack timeline</h1>
      <div className="flex gap-2 flex-wrap max-w-full">
        {offset>0&&<button onClick={()=>page(offset-20)}>Previous</button>}
        {item&&<select aria-label="Incident" value={index} onChange={e=>choose(Number(e.target.value))}>{data.items.map((c,i)=><option key={c.id} value={i}>#{c.id} · {c.host} / {c.account}</option>)}</select>}
        {data?.more&&<button onClick={()=>page(offset+20)}>Next</button>}
        <button onClick={()=>refresh(v=>v+1)}>Refresh</button>
      </div>
    </div>
    {error?'Could not load incidents. Check System health.':!data?'Loading timeline…':item?<Board key={item.id} item={item} data={data}/>:'No incidents on this page.'}
  </section>
}
