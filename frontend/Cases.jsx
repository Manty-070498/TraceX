import React,{useEffect,useState} from 'react'
import './cases.css'

const levels=['Critical','High','Medium','Low']
async function api(path='',body){
  const r=await fetch('/api/cases'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{cache:'no-store'})
  if(r.status===401){location.replace('/login');throw Error('Session expired')}
  const data=await r.json().catch(()=>null)
  if(!r.ok||!data)throw Error(typeof data?.detail==='string'?data.detail:'Cases unavailable. Check your connection and refresh.')
  return data
}
export default function Cases(){
  const [queue,setQueue]=useState({items:[],files:[]}),[selected,select]=useState(null)
  const [history,setHistory]=useState([]),[error,fail]=useState(''),[busy,wait]=useState(true)
  const [query,search]=useState(''),[message,notify]=useState('')
  async function load(id,success=''){
    wait(true);fail('');notify(success)
    try{
      const q=await api()
      const row=q.items.find(i=>i.id===id)||q.items[0]
      const entries=row?await api('/'+row.id):[]
      setQueue(q);select(row);setHistory(entries)
    }catch(e){fail(e.message)}finally{wait(false)}
  }
  useEffect(()=>{load()},[])
  const latest=history[0]
  async function save(e){
    e.preventDefault()
    const data=Object.fromEntries(new FormData(e.currentTarget))
    data.attachment=Number(data.attachment)||null
    data.version=latest?.version||0
    wait(true);fail('');notify('')
    try{
      await api('/'+selected.id,data)
      await load(selected.id,'Saved to case history.')
    }catch(e){fail(e.message);wait(false)}
  }
  const states=latest?.state==='Closed'?['Open']:['Open','Investigating',...(latest?['Resolved']:[]),...(latest?.state==='Resolved'?['Closed']:[])]
  const risk=selected?.risk||0
  const severity=latest?.severity||levels[risk>=80?0:risk>=60?1:risk>=40?2:3]
  const visible=queue.items.filter(i=>[i.id,i.title,i.state||'Untriaged',i.owner||'Unassigned'].join(' ').toLowerCase().includes(query.toLowerCase()))
  return <section className="cases">
    <header><h1>Investigation cases</h1><button disabled={busy} onClick={()=>load(selected?.id)}>Refresh</button></header>
    {message&&<p role="status">{message}</p>}{error&&<p role="alert">{error}</p>}
    <div className="casegrid">
      <aside><h2>Incident queue · {queue.items.length}</h2>
        <input type="search" aria-label="Search cases" placeholder="Search incident, owner or status" value={query} onChange={e=>search(e.target.value)}/>
        {visible.map(i=><button disabled={busy} key={i.id} aria-current={selected?.id===i.id} onClick={()=>load(i.id)}>
          <small>#{i.id} · {i.state||'Untriaged'}</small><strong>{i.title}</strong>{i.owner||'Unassigned'} · {i.priority||'No'} priority
        </button>)}
        {!visible.length&&<p>{busy?'Loading…':query?'No matches':'No incidents available'}</p>}
      </aside>
      {selected&&<div><form key={selected.id+'-'+(latest?.version||0)} onSubmit={save}>
        <small>INCIDENT #{selected.id} · AUTOMATED RISK {risk}/100</small>
        <h2>{selected.title}</h2>
        <fieldset disabled={busy}>
          <label>Assigned analyst<input name="owner" maxLength={80} defaultValue={latest?.owner||''} placeholder="Unassigned"/></label>
          <label>Status<select name="state" defaultValue={latest?.state==='Closed'?'Open':latest?.state||'Open'}>{states.map(s=><option key={s}>{s}</option>)}</select></label>
          {['priority','severity'].map(k=><label key={k}>{k==='priority'?'Priority':'Case severity'}<select name={k} defaultValue={latest?.[k]||severity}>{levels.map(s=><option key={s}>{s}</option>)}</select></label>)}
          <label>Attach stored evidence<select name="attachment"><option value="">No new attachment</option>{queue.files.filter(f=>!history.some(h=>h.attachment===f.id)).map(f=><option key={f.id} value={f.id}>#{f.id} · {f.filename}</option>)}</select></label>
          <label>Investigation note<textarea name="note" maxLength={4000} rows={4} placeholder="Explain findings, resolution, closure or reopening…"/></label>
        </fieldset>
        <header><span>{latest?.state==='Resolved'?'Choose Closed and add a closure note.':'Resolve before closing a case.'}</span>
        <button disabled={busy}>{busy?'Working…':!latest?'Create case':latest.state==='Closed'?'Reopen case':'Save update'}</button></header>
      </form>
      <article><h2>Activity history</h2>{!latest&&<p>Create a case to start tracking this incident.</p>}
      {history.map(h=><div key={h.version}><small>{new Date(h.created).toLocaleString()} · {h.actor} · v{h.version}</small>
        <strong>{h.state} · {h.owner||'Unassigned'}</strong>{h.priority} priority · {h.severity} severity
        {h.note&&<p>{h.note}</p>}{h.attachment&&<details><summary>Evidence #{h.attachment} · {h.filename}</summary>SHA-256 verified at attachment<br/>{h.sha256}</details>}
      </div>)}</article></div>}
    </div></section>
}

