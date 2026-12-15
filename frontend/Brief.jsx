import {messages} from './LocalAI'
import React,{useState} from 'react'

export default function Brief({item,ai}){
  const [goal,change]=useState('triage')
  const [busy,setBusy]=useState(false)
  const [focus,setFocus]=useState([])
  const [notice,setNotice]=useState('')
  const b=item.brief
  if(!b)return <p className="p-5">Start Phase-08-Incident-Summary.ps1 to load the incident summary.</p>
  const anchor=id=>'incident-'+item.id+'-event-'+id
  async function prioritize(){
    setBusy(true);setNotice('');setFocus([])
    try{
      const result=await fetch('/api/incidents/'+item.id+'/highlights?goal='+goal,{
        method:'POST',headers:{'X-TraceX-Review':'1'},signal:AbortSignal.timeout(110000)})
      const data=await result.json()
      if(data.mode==='offline'){setNotice(messages[data.reason]||messages.invalid);return}
      const selected=data.event_ids.map(id=>b.findings.find(f=>f.ids[0]===id))
      if(!result.ok||!selected.length||selected.some(f=>!f))throw Error()
      setFocus(selected)
    }catch{setNotice('AI highlights unavailable. The offline summary is still available.')}
    finally{setBusy(false)}
  }
  return <section id={'brief-'+item.id} className="border-b border-slate-700 p-6">
    <div className="flex flex-wrap gap-2 items-center justify-between">
      <h3 className="font-semibold text-lg">Incident summary</h3>
      <span className="rounded-full bg-slate-800 text-slate-300 px-3 py-1 text-xs">Rule-based · {b.minutes} min</span>
    </div>
    <p className="mt-3 leading-relaxed break-words">{b.summary}</p>
    <p className="mt-3 text-sm text-amber-200">{b.caveat}</p>
    <div className="flex flex-wrap items-center gap-3 mt-4">
      <select className="bg-slate-900 border border-slate-600 rounded-lg p-2 text-sm" aria-label="Investigation focus" value={goal} disabled={busy} onChange={e=>{change(e.target.value);setFocus([]);setNotice('')}}>
        <option value="triage">Triage priorities</option>
        <option value="identity">Account and access review</option>
        <option value="impact">Potential impact</option>
      </select>
      <button disabled={busy||ai?.state!=='ready'} className="rounded-lg bg-teal-300 text-slate-950 font-semibold px-3 py-2 text-sm disabled:opacity-50" onClick={prioritize}>{busy?'Prioritizing...':'Prioritize with local AI'}</button>
    </div>
    {notice&&<p role="status">{notice}</p>}
    {focus.length>0&&<section className="mt-4 text-sm">
      <b>AI-selected priorities / Analyst review required</b>
      {focus.map((f,i)=><div key={f.ids[0]} className="border-l-2 border-teal-400 my-3 pl-3">
        <strong>{i+1}. {f.label}</strong>
        <p>{f.check}</p>
        {f.ids.map(id=><a key={id} className="inline-block text-teal-200 underline mr-3" href={'#'+anchor(id)}>Event #{id}</a>)}
      </div>)}
    </section>}
    <details className="mt-5">
      <summary className="cursor-pointer font-semibold text-teal-200">Investigation and remediation · {b.findings.length} findings</summary>
      <p className="text-sm mt-2 text-slate-400">Review these steps before taking action. TraceX makes no changes to the affected systems.</p>
      {b.findings.map(f=><article className="border-t border-slate-700 mt-4 pt-4 text-sm" key={f.ids[0]}>
        <div className="flex flex-wrap gap-2 items-center">
          <strong>{f.label} {f.count>1&&('× '+f.count)}</strong>
          {f.ids.map(id=><a key={id} className="text-teal-300 underline underline-offset-4" href={'#'+anchor(id)}>Event #{id}</a>)}
        </div>
        <p className="mt-2 text-slate-300"><b>Verify</b> · {f.check}</p>
        <p className="mt-1 text-slate-300"><b>Respond</b> · {f.remedy}</p>
      </article>)}
    </details>
  </section>
}
