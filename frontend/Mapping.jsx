import React,{useState} from 'react'

export default function Mapping({event,caseId,catalog,ruleset}){
  const a=event.attack
  const [history,setHistory]=useState(a.history)
  const [busy,setBusy]=useState(false)
  const [message,setMessage]=useState('')
  const latest=history[0]
  const choice=latest?.ruleset===ruleset?latest.technique:'auto'
  const [selection,select]=useState(choice)
  const key=choice==='auto'?a.suggestion:choice
  const technique=catalog[key]
  async function save(e){
    e.preventDefault()
    const form=e.currentTarget
    const values=Object.fromEntries(new FormData(form))
    setBusy(true);setMessage('')
    try{
      const r=await fetch('/api/incidents/'+caseId+'/events/'+event.id+'/reviews',{
        method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({...values,ruleset,previous:latest?.id||0})})
      const body=await r.json()
      if(!r.ok)throw Error(typeof body.detail==='string'?body.detail:'Enter a reviewer and a reason.')
      setHistory([body,...history])
      form.elements.note.value=''
      setMessage('Review saved')
    }catch(err){setMessage(err.message)}
    finally{setBusy(false)}
  }
  return <section className="mt-3 bg-slate-900 border border-slate-700 rounded-lg px-4 py-3 text-sm">
    <div className="flex flex-wrap gap-2 justify-between items-center">
      {technique?<a href={technique.url} target="_blank" rel="noreferrer" className="font-semibold text-teal-300 underline underline-offset-4">{key} · {technique.name} ↗</a>:<span className="text-slate-300">Unmapped</span>}
      <span className="text-xs text-slate-300">{choice!=='auto'?'Analyst decision':a.confidence?a.confidence+' confidence · Suggested':'Insufficient evidence'}</span>
    </div>
    {technique&&<p className="mt-2">Possible tactics · {technique.tactics} · Technique v{technique.version}</p>}
    {choice!=='auto'&&<p className="mt-2 break-words">{latest.analyst} · {latest.note}</p>}
    <p className="mt-2 text-slate-400">{choice!=='auto'&&('Original suggestion: '+(a.suggestion||'none')+'. ')}{a.why}
      {a.supporting.length>0&&' Supporting event IDs: '+a.supporting.join(', ')}
    </p>
    <details className="mt-2">
      <summary className="text-teal-200 cursor-pointer">Review mapping · {history.length} saved</summary>
      <form onSubmit={save} className="logs grid gap-3 py-3">
        <label>Decision<select name="technique" value={selection} onChange={e=>select(e.target.value)}>
          <option value="auto">Use automatic suggestion</option>
          <option value="unmapped">Leave unmapped</option>
          {Object.entries(catalog).map(([id,t])=><option key={id} value={id}>{id} · {t.name}</option>)}
        </select></label>
        <label>Reviewer<input name="analyst" required maxLength={80} placeholder="Your name"/></label>
        <label>Evidence or reason<input name="note" required maxLength={800} placeholder="What supports your decision?"/></label>
        <button disabled={busy} className="justify-self-start bg-teal-300 text-slate-950 font-semibold">{busy?'Saving…':'Save review'}</button>
        <output role="status">{message}</output>
      </form>
      {history.map(h=><p className="border-t border-slate-700 py-2 break-words" key={h.id}>{h.created} · {h.analyst} · {h.technique} · Rules v{h.ruleset} · {h.note}</p>)}
    </details>
  </section>
}
