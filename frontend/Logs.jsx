import Feed from './Feed'
import React,{useState,useEffect} from 'react'
const sources=['Windows','PowerShell','Network','Wazuh']
const options=sources.map(s=><option key={s}>{s}</option>)
async function api(url,init){
  const response=await fetch('/api/'+url,init)
  const data=await response.json()
  if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'Check the file and connection')
  return data
}
export default function Logs({visible=true}){
  const [actor,setActor]=useState('')
  const [source,setSource]=useState('Windows')
  const [filter,setFilter]=useState('')
  const [q,search]=useState('')
  const [offset,page]=useState(0)
  const [rows,show]=useState({items:[]})
  const [errors,reject]=useState([])
  const [busy,wait]=useState(false)
  const [notice,tell]=useState('')
  const [failure,fail]=useState('')
  const [checked,setChecked]=useState(null)
  const [version,reload]=useState(0)
  useEffect(()=>{
    if(!visible)return
    reload(v=>v+1)
    const timer=setInterval(()=>reload(v=>v+1),10000)
    return ()=>clearInterval(timer)
  },[visible])
  useEffect(()=>{
    let active=true
    const timer=setTimeout(async()=>{
      try{
        const data=await api('events?'+new URLSearchParams({q,source:filter,offset}))
        if(active){show(data);fail('');setChecked(Date.now())}
      }catch(e){if(active){show({items:[]});fail('Cannot load events. Check the TraceX server.')}}
    },200)
    return ()=>{active=false;clearTimeout(timer)}
  },[filter,q,offset,version])
  useEffect(()=>{api('rejections').then(reject).catch(()=>reject(null))},[version])
  async function upload(e){
    e.preventDefault()
    const file=e.currentTarget.elements.log.files[0]
    if(!file||file.size>2097152)return tell('Choose a file up to 2 MiB.')
    wait(true);tell('Checking records…')
    try{
      const data=await api('imports?'+new URLSearchParams({actor,source,filename:file.name}),
        {method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file})
      tell('Evidence #'+data.id+' · '+(data.replay?'Already imported. No changes.':
        data.added+' added · '+data.duplicates+' duplicates · '+data.rejected+' rejected')+'\nSHA-256 '+data.sha256)
      page(0);search('');setFilter(source==='Wazuh'?'Wazuh':'');reload(v=>v+1)
    }catch(err){tell('Import failed. '+err.message)}
    finally{wait(false)}
  }
  return <section className="logs py-8">
    <h1 className="text-3xl font-semibold">Security events</h1>
    {visible&&<Feed selected={filter==='Wazuh'} toggle={()=>{setFilter(filter==='Wazuh'?'':'Wazuh');page(0);search('')}}/>}
    <form onSubmit={upload} className="my-5 p-5 rounded-xl border border-slate-700 bg-slate-900">
      <h2 className="text-lg font-semibold">Import a log</h2>
      <p className="text-slate-400 text-sm mt-1">CSV, JSON or Wazuh JSONL · 2 MiB · 5,000 records maximum</p>
      <div className="flex flex-wrap gap-3 items-end my-4">
        <label>Source<select value={source} onChange={e=>setSource(e.target.value)}>{options}</select></label>
        <label>Collector<input required maxLength={100} placeholder="Your name" value={actor} onChange={e=>setActor(e.target.value)}/></label>
        <label className="min-w-0 flex-1 basis-56">Evidence file<input required name="log" type="file" accept=".csv,.json,.ndjson,.jsonl" onChange={e=>{
          const name=e.target.files[0]?.name.split('.')[0]
          if(sources.includes(name))setSource(name)
          else if(name==='alerts'||/[.](jsonl|ndjson)$/i.test(e.target.files[0]?.name))setSource('Wazuh')
        }}/></label>
        <button disabled={busy} className="bg-teal-300 text-slate-950 font-semibold">{busy?'Importing…':'Import log'}</button>
      </div>
      <details className="text-sm text-slate-300" key={source} open={source==='Wazuh'}><summary>Required fields and examples</summary>
        
        {source==='Wazuh'?<p>Use manager alerts.json, JSON lines, a JSON array or an indexer hits export. The table refreshes every 10 seconds. Search by agent ID, rule ID or description.</p>:<p>Use timestamp (2026-12-15T10:00:00+05:30) and activity. Optional text fields include host, account, ip and record_id. Use a unique record_id per source and host. Try the samples folder.</p>}</details>
      <output className="block whitespace-pre-wrap break-all text-sm mt-2">{notice}</output>
    </form>
    <details className="mb-6 text-amber-200 text-sm"><summary>Rejected records · {errors?.length??'Unavailable'} shown (latest 50)</summary>
      {errors?.map(r=><p key={r.evidence_id+'-'+r.row_number}>#{r.evidence_id} {r.filename} · Record {r.row_number} · {r.reason}</p>)}</details>
    <div className="flex flex-wrap gap-3 mb-4">
      <input className="flex-1" aria-label="Search events" maxLength={150} placeholder="Search activity, host, IP, account, rule or agent" value={q} onChange={e=>{search(e.target.value);page(0)}}/>
      <select aria-label="Filter source" value={filter} onChange={e=>{setFilter(e.target.value);page(0)}}><option value="">All sources</option>{options}</select>
    </div>
    <div className="flex flex-wrap items-center justify-between gap-2 mb-2 text-sm">
      <span className="text-slate-400">Auto-refresh every 10 seconds</span>
      {failure?<span role="alert" className="text-amber-300">Refresh failed</span>:
        checked?<span key={checked} className="refresh-stamp inline-flex items-center gap-2 rounded-lg px-3 py-1 text-teal-200">
          <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
            <path d="M21 10a9 9 0 1 0-2 8M21 4v6h-6"/>
          </svg>
          Last checked {new Date(checked).toLocaleTimeString()}
        </span>:<span>Checking events…</span>}
    </div>
    <div className="overflow-auto"><table className="text-sm text-left w-full">
      <thead><tr>{['Time (UTC)','Source','Activity','Host / account','IP address','Evidence'].map(v=><th key={v}>{v}</th>)}</tr></thead>
      <tbody>{rows.items.map(r=><tr key={r.id}>
        <td title={r.original}>{r.time.replace('T',' ').replace('+00:00','')}</td><td>{r.source}{r.wazuh&&<div className="text-teal-300">Agent {r.wazuh.agent_id}</div>}</td>
        <td>{r.activity}{r.wazuh&&<details className="mt-1 text-xs text-slate-300">
          <summary className="cursor-pointer">Rule {r.wazuh.rule_id} / Level {r.wazuh.level} / {r.wazuh.severity}</summary>
          <p>{r.wazuh.description}</p><p>Manager {r.wazuh.manager} / Alert {r.wazuh.alert_id}</p>
        </details>}</td>
        <td>{r.host||'—'}<br/>{r.account}</td><td>{r.ip||'—'}</td>
        <td>#{r.evidence} · {r.filename} · Record {r.row}</td></tr>)}</tbody></table></div>
    {!rows.items.length&&<p className="py-6 text-slate-400">{failure||'No matching events. Import a log or change the filters.'}</p>}
    <div className="flex justify-between mt-4 items-center"><button disabled={!offset} onClick={()=>page(offset-50)}>Previous</button>Page {offset/50+1}<button disabled={!rows.more} onClick={()=>page(offset+50)}>Next</button></div>
  </section>
}
