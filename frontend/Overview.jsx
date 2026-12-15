import React,{useState,useEffect,useRef} from 'react'
import {scaleLinear,area,line,curveMonotoneX,arc,pie,utcFormat} from 'd3'
import Icon from './Icon'
const palette={Critical:'#fa7189',High:'#ffac65',Medium:'#a38afa',Low:'#35cbb4'}
const clock=utcFormat('%H:%M:%S'), minute=utcFormat('%H:%M'),day=utcFormat('%d %b')
const total=n=>n.toLocaleString()
function Trend({trend,hours,change}){
  const {counts,start,step}=trend
  const [hover,point]=useState(null)
  const [width,size]=useState(520)
  const box=useRef(null)
  useEffect(()=>{
    const ob=new ResizeObserver(([e])=>size(Math.max(200,e.contentRect.width)))
    ob.observe(box.current)
    return ()=>ob.disconnect()
  },[])
  const x=scaleLinear([0,counts.length-1],[30,width-26])
  const y=scaleLinear([0,Math.max(4,...counts)],[174,16]).nice(4)
  const time=i=>new Date((start+i*step)*1000)
  const path=generator=>generator.x((d,i)=>x(i)).y1(y).curve(curveMonotoneX)(counts)
  const ticks=Array.from({length:width<390?4:6},(_,i)=>i)
  const index=hover===null?null:Math.min(hover,counts.length-1)
  const label=i=>hours===168?day(time(i)):minute(time(i))
  return <article className="surface trend">
    <div className="panel-head"><h2>Event activity</h2>
      <div className="interval">{[1,6,24,168].map(h=><button aria-pressed={h===hours} key={h} onClick={()=>change(h)}>{h===168?'7d':h+'h'}</button>)}</div>
    </div>
    <p>{total(counts.reduce((a,b)=>a+b,0))} events received · {step<3600?step/60+' min':step/3600+' hr'} intervals · UTC</p>
    <div ref={box} className="plot">
      <svg width="100%" height="206" tabIndex={0} role="img" aria-label="Events by receipt time. Use left and right arrow keys to inspect counts."
        onKeyDown={e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();point(Math.max(0,Math.min(counts.length-1,(index??0)+(e.key==='ArrowRight'?1:-1))))}}}
        onPointerMove={e=>point(Math.max(0,Math.round(x.invert(e.clientX-e.currentTarget.getBoundingClientRect().left))))}
        onPointerLeave={()=>point(null)} onBlur={()=>point(null)}>
        <defs><linearGradient id="tx-fill" x1="0" y1="0" x2="0" y2="1"><stop stopColor="var(--accent)" stopOpacity=".34"/><stop offset="1" stopColor="var(--accent)" stopOpacity=".015"/></linearGradient></defs>
        {y.ticks(4).filter(Number.isInteger).map(n=><g key={n}><text x="1" y={y(n)+4}>{n}</text><line y1={y(n)} y2={y(n)} x1="30" x2={width-24} stroke="var(--edge)" strokeDasharray="3 4"/></g>)}
        {ticks.map(i=>{const j=Math.round(i*(counts.length-1)/(ticks.length-1));return <text key={i} textAnchor="middle" x={x(j)} y="198">{label(j)}</text>})}
        <path d={path(area().y0(174))} fill="url(#tx-fill)"/>
        <path d={line().x((d,i)=>x(i)).y(y).curve(curveMonotoneX)(counts)} stroke="var(--accent)" strokeWidth="2.5" fill="none"/>
        {index!==null&&<g><line x1={x(index)} x2={x(index)} y1="12" y2="174" stroke="var(--muted)" strokeDasharray="4 4"/><circle cx={x(index)} cy={y(counts[index])} r="5" fill="var(--accent)" stroke="var(--panel)" strokeWidth="2"/></g>}
      </svg>
      {index!==null&&<output className="tip" style={{left:Math.min(width-147,Math.max(0,x(index)-70))}}>{day(time(index))} · {minute(time(index))}<b>{counts[index]} events</b></output>}
    </div>
  </article>
}

function Severity({distribution}){
  const [focus,highlight]=useState('')
  const rows=Object.keys(palette).map(label=>({label,n:distribution[label]||0}))
  const n=rows.reduce((s,r)=>s+r.n,0)
  const selected=rows.find(r=>r.label===focus)
  const parts=pie().sort(null).value(r=>r.n)(rows.filter(r=>r.n))
  return <article className="surface severity">
    <h2>Alert severity</h2><p>All stored Wazuh alerts</p>
    <div className="ring-area">
      <svg viewBox="-96 -96 192 192" aria-label={n+' Wazuh alerts'} role="img">
        <circle r="74" fill="none" stroke="var(--edge)" strokeWidth="19"/>
        {parts.map(d=><path key={d.data.label} d={arc().innerRadius(64).outerRadius(focus===d.data.label?90:84).cornerRadius(4).padAngle(.032)(d)}
          fill={palette[d.data.label]} opacity={focus&&focus!==d.data.label ? .35 : 1} onPointerEnter={()=>highlight(d.data.label)} onPointerLeave={()=>highlight('')}/>)}
        <text y="5" textAnchor="middle" className="ring-total">{total(selected?.n??n)}</text>
        <text y="25" textAnchor="middle">{focus||'Alerts'}</text>
      </svg>
      <div>{rows.map(r=><button key={r.label} onFocus={()=>highlight(r.label)} onBlur={()=>highlight('')} onMouseEnter={()=>highlight(r.label)} onMouseLeave={()=>highlight('')} onClick={()=>highlight(r.label)}>
        <i style={{background:palette[r.label]}}/>{r.label}<b>{total(r.n)}</b><span>{n?Math.round(r.n/n*100):0}%</span></button>)}</div>
    </div>
  </article>
}

function Feed({rows,go}){
  const [selected,set]=useState(null)
  return <article className="surface latest">
    <div className="panel-head"><h2>Recent events</h2><button onClick={()=>go('Security events')}>View all <Icon name="arrow" size={16}/></button></div>
    <div className="table-scroll"><table><thead><tr>{['Received (UTC)','Activity','Source','Host','Severity',''].map(h=><th key={h}>{h}</th>)}</tr></thead>
      <tbody>{rows.slice(0,8).map(e=>{
        const title=e.description||e.activity
        const active=selected===e.id
        return <React.Fragment key={e.id}><tr className="pick" onClick={()=>set(active?null:e.id)}>
          <td>{day(new Date(e.acquired_at))} · {clock(new Date(e.acquired_at))}</td>
          <td><button aria-expanded={active} title={title}>{title}</button></td>
          <td>{e.source}</td><td>{e.host||'—'}</td>
          <td>{e.severity?<span className={'pill '+e.severity}>{e.severity}</span>:'—'}</td>
          <td>{active?'−':'+'}</td>
        </tr>
        {active&&<tr><td colSpan="6"><div className="event-detail"><b>Event #{e.id} · {e.activity}</b>
          <p>{title}</p><p>Occurred {new Date(e.occurred_at).toISOString()} · Account {e.account||'—'} · IP {e.ip||'—'}</p>
          <p>Evidence #{e.evidence} · {e.filename} · Record {e.row_number}{e.rule_id&&' · Rule '+e.rule_id+' · Agent '+e.agent_id}</p></div></td></tr>}
        </React.Fragment>})}</tbody></table></div>
    {!rows.length&&<p className="empty">No events yet. Open Security events to import a log.</p>}
  </article>
}

export default function Overview({go}){
  const [hours,setHours]=useState(6),[data,set]=useState(null),[error,fail]=useState(false)
  const [version,reload]=useState(0)
  useEffect(()=>{
    let active=true,timer
    async function poll(){
      try{
        const r=await fetch('/api/overview?hours='+hours,{cache:'no-store',signal:AbortSignal.timeout(8500)})
        if(r.status===401){location.replace('/login');return}
        if(!r.ok)throw Error()
        const d=await r.json()
        if(active){set({...d,hours});fail(false)}
      }catch{if(active)fail(true)}
      finally{if(active)timer=setTimeout(poll,10000)}
    }
    poll()
    return ()=>{active=false;clearTimeout(timer)}
  },[hours,version])
  const n=data&&Object.values(data.distribution).reduce((a,b)=>a+b,0)
  return <section className="overview">
    <div className="title-row"><div><h1>SOC overview</h1>
      <p>Security events and incident activity</p></div>
      <div className="updates">{data&&<span key={data.updated} className="refresh-stamp">Updated {clock(new Date(data.updated))} UTC</span>}
        <button onClick={()=>reload(v=>v+1)}><Icon name="refresh" size={16}/>Refresh</button></div>
    </div>
    {error&&<p className="warn" role="alert">Unable to refresh. {data?'Showing the last available snapshot.':'Check the Phase 14 deployment.'}</p>}
    {!data&&!error&&<p role="status">Loading event activity…</p>}
    {data&&<>
      <div className="metrics">{[
        ['Security events','Total events',data.events,data.files+' evidence files','Security events'],
        ['alerts','Wazuh alerts',n,'Reader · '+data.reader.state,'Security events'],
        ['Incidents','Open incidents',data.opened,'Across '+data.hosts+' observed hosts','Incidents'],
        ['critical','Critical incidents',data.critical,'Open · Score 80–100','Incidents']
      ].map(([icon,label,value,note,target])=><button className="surface metric" key={label} onClick={()=>go(target)}>
        <div><span>{label}</span><i><Icon name={icon}/></i></div>
        <strong>{total(value)}</strong><small>{note}</small>
      </button>)}</div>
      <div className="charts"><Trend trend={data.trend} hours={data.hours} change={setHours}/><Severity distribution={data.distribution}/></div>
      <Feed rows={data.latest} go={go}/>
    </>}
  </section>
}

