import LocalAI,{useLocalAI} from './LocalAI'
import Brief from './Brief'
import Mapping from './Mapping'
import React,{useState,useEffect} from 'react'

const colors={Critical:'#ff8896',High:'#ffb478',Medium:'#f4da76',Low:'#88d8ff'}
function utc(t){return t.replace('T',' ').replace('+00:00','')}
function Case({item,catalog,ruleset,ai}){
  const [exporting,setExporting]=useState(false)
  const [error,setError]=useState('')
  async function download(){
    setError('');setExporting(true)
    try{
      const response=await fetch('/api/incidents/'+item.id+'/report.pdf',{cache:'no-store'})
      if(!response.ok||!response.headers.get('content-type')?.includes('application/pdf'))throw Error()
      const url=URL.createObjectURL(await response.blob())
      const link=document.createElement('a')
      link.href=url;link.download='TraceX-Incident-'+item.id+'.pdf'
      document.body.append(link);link.click();link.remove()
      setTimeout(()=>URL.revokeObjectURL(url),60000)
    }catch{setError('PDF unavailable. Refresh the incident or restart with Phase-09-PDF-Reports.ps1.')}
    finally{setExporting(false)}
  }
  const events=item.events
  const duration=(Date.parse(events.at(-1).time)-Date.parse(events[0].time))/60000
  const color=colors[item.severity]
  return <article className="border border-slate-700 rounded-2xl my-6 overflow-hidden">
    <header className="banner p-6 flex flex-wrap justify-between gap-5">
      <div className="min-w-0 break-words">
        <div className="uppercase text-xs tracking-widest text-teal-300">Incident #{item.id} · {item.status}</div>
        <h2 className="text-xl font-semibold my-2">{item.title}</h2>
        <p className="text-sm text-slate-300">{events.length} events · {new Set(events.map(e=>e.source)).size} sources · {Number(duration.toFixed(2))} min elapsed</p>
      </div>
      <div className="w-44" style={{color}}>
        <div className="flex justify-between items-center"><b>{item.severity}</b><strong className="text-xl">{item.risk}/100</strong></div>
        <div className="rounded-full h-2 bg-slate-700 my-2"><div className="h-full rounded-full" style={{background:color,width:item.risk+'%'}}/></div>
        <span className="text-xs text-slate-300">Rule-based priority</span>
      </div>
      <div className="flex items-center">
        <button onClick={download} disabled={exporting} className="cursor-pointer rounded-lg bg-teal-300 text-slate-950 py-2 px-4 font-semibold disabled:opacity-50">{exporting?'Preparing PDF…':'Download PDF'}</button>
      </div>
    </header>
    {error&&<p role="alert" className="px-6 pt-4 text-amber-200">{error}</p>}
    <Brief item={item} ai={ai}/>
    <div className="p-6">
      <h3 className="font-semibold">Why these events are linked</h3>
      <p className="mt-1 text-sm text-slate-300 break-words">Each event matches host <b>{item.host}</b> and account <b>{item.account}</b> within {item.minutes} minutes. The unusual login connects the activity. A shared IP alone never creates a match.</p>
      <ol className="mt-6">
        {events.map(e=><li id={'incident-'+item.id+'-event-'+e.id} key={e.id} className="relative border-l border-slate-600 pl-6 pb-6 last:pb-1">
          <span className="absolute -left-1.5 top-1.5 rounded-full bg-teal-300 w-3 h-3"/>
          <div className="flex flex-wrap justify-between gap-2">
            <div>
              <time className="text-xs font-mono text-slate-400">{utc(e.time)} UTC · {e.source}</time>
              <div className="font-semibold mt-1">{e.activity}</div>
            </div>
            <div className="text-teal-200 text-sm">{e.reason}</div>
          </div>
          <div className="text-xs text-slate-400 mt-1 break-all">Event #{e.id} | Evidence #{e.evidence} · {e.file} · Record {e.row}{e.ip?' · '+e.ip:''}</div>
          {e.attack&&<Mapping event={e} caseId={item.id} catalog={catalog} ruleset={ruleset}/>}
        </li>)}
      </ol>
    </div>
  </article>
}

export default function Incidents(){
  const [ai,recheck]=useLocalAI()
  const [data,setData]=useState(null)
  const [error,setError]=useState(false)
  const [offset,page]=useState(0)
  const [version,refresh]=useState(0)
  useEffect(()=>{
    const ctrl=new AbortController()
    setError(false);setData(null)
    fetch('/api/incidents?offset='+offset,{cache:'no-store',signal:ctrl.signal})
      .then(r=>{if(!r.ok)throw Error();return r.json()})
      .then(setData).catch(()=>{if(!ctrl.signal.aborted)setError(true)})
    return ()=>ctrl.abort()
  },[offset,version])
  return <section className="py-8">
    <div className="flex justify-between items-center">
      <h1 className="text-3xl font-semibold">Incidents</h1>
      <button className="bg-teal-300 text-slate-950 px-4 py-2 rounded-lg font-semibold" onClick={()=>refresh(v=>v+1)}>Refresh</button>
    </div>
    <LocalAI status={ai} recheck={recheck}/>
    <p className="mt-3 text-slate-300">Highest risk first · Review the evidence before confirming an incident.</p>
    <p className="mt-3 text-sm text-teal-200">{data&&(data.ruleset?'MITRE ATT&CK | TraceX rules v'+data.ruleset+' | Suggestions require analyst review.':'Phase 04 server detected. Open the URL from Phase-05-MITRE-Mapping.ps1.')}</p>
    <details className="mt-4 text-sm text-slate-300"><summary className="cursor-pointer">Scoring rules</summary>
      <p className="my-2">An unusual Windows login (+20) needs two preceding failures (+15 together) or at least one later signal. PowerShell adds 20, an administrator group change adds 25 and an outbound transfer adds 20. Each category scores once.</p>
      <p>Low 0–39 · Medium 40–59 · High 60–79 · Critical 80–100</p>
    </details>
    {error?<p role="alert">Cannot load incidents. Check the Phase 05 server and PostgreSQL.</p>:!data?<p>Loading incidents…</p>:<>
      {!data.items.length&&<p className="py-10">No matching incidents on this page. Check Security events for related activity within {data.minutes} minutes.</p>}
      {data.items.map(item=><Case ai={ai} key={item.id} item={item} catalog={data.techniques} ruleset={data.ruleset}/>)}
      {(offset>0||data.more)&&<div className="flex justify-between"><button disabled={!offset} onClick={()=>page(offset-20)}>Previous</button><button disabled={!data.more} onClick={()=>page(offset+20)}>Next</button></div>}
    </>}
  </section>
}
