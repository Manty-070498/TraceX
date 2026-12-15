import Markdown from './Markdown.jsx'
import React,{useEffect,useRef,useState} from 'react'

async function api(path,options={}){
  const r=await fetch('/api/copilot/'+path,{cache:'no-store',...options})
  if(r.status===404)throw Error('Start Phase-12.1-AI-Copilot.ps1 and refresh TraceX.')
  const data=await r.json()
  if(!r.ok)throw Error(typeof data.detail==='string'?data.detail:'Could not complete the request.')
  return data
}
const prompts=['What happened?','Explain the risk score','Show the timeline','What should I investigate next?']

export default function Copilot(){
  const [mode,setMode]=useState('general')
  const general=mode==='general'
  const [cases,loadCases]=useState([]),[history,loadHistory]=useState([])
  const [turns,show]=useState([]),[thread,setThread]=useState(null)
  const [incident,select]=useState(''),[question,write]=useState('')
  const [busy,wait]=useState(false),[error,fail]=useState('')
  const pane=useRef(null)
  useEffect(()=>{
    api('cases').then(rows=>{loadCases(rows);select(String(rows[0]?.id||''))}).catch(e=>fail(e.message))
    api('history').then(loadHistory).catch(e=>fail(e.message))
  },[])
  useEffect(()=>{if(pane.current)pane.current.scrollTop=pane.current.scrollHeight},[turns,busy])
  function reset(){setThread(null);show([]);write('');fail('')}
  async function removeChat(h){
    if(busy||!window.confirm('Delete this entire chat from TraceX?\n\n'+h.question.slice(0,100)+'\n\nThis cannot be undone. Existing backups are unchanged.'))return
    wait(true);fail('')
    try{
      await api('history/'+h.thread,{method:'DELETE',headers:{'X-TraceX-Review':'1'}})
      if(thread===h.thread){setThread(null);show([])}
      loadHistory(old=>old.filter(row=>row.thread!==h.thread))
      loadHistory(await api('history'))
    }catch(e){fail(e.message)}finally{wait(false)}
  }
  async function open(h){
    wait(true);fail('')
    try{
      const rows=await api('history/'+h.thread)
      setMode(h.mode);select(String(h.incident||cases[0]?.id||''));setThread(h.thread);show(rows);write('')
    }catch(e){fail(e.message)}finally{wait(false)}
  }
  async function send(text){
    if(busy||!text.trim())return
    wait(true);fail('');write(text)
    try{
      const turn=await api('ask',{method:'POST',headers:{'Content-Type':'application/json','X-TraceX-Review':'1'},
        body:JSON.stringify({thread,incident:general?null:Number(incident)||null,question:text,mode})})
      setThread(turn.thread);show(old=>[...old,turn]);write('')
      loadHistory(old=>[turn,...old.filter(h=>h.thread!==turn.thread)].slice(0,50))
    }catch(e){fail(e.message)}finally{wait(false)}
  }
  return <section className="copilot grid gap-4 md:grid-cols-[230px_minmax(0,1fr)] mt-7">
    <aside className="rounded-xl bg-slate-900 p-4 border border-slate-700">
      <button className="w-full p-2 rounded-lg bg-teal-300 text-slate-950 font-semibold" disabled={busy} onClick={reset}>+ New chat</button>
      <h2 className="text-slate-400 text-xs tracking-widest my-4">RECENT CHATS</h2>
      <div className="max-h-36 md:max-h-[520px] overflow-auto">
      {history.length===0&&<p className="text-sm text-slate-400">No saved chats yet.</p>}
      {history.map(h=><div key={h.thread} className="flex items-center gap-1">
        <button style={{minWidth:0,flex:1}} disabled={busy} aria-pressed={thread===h.thread} onClick={()=>open(h)}
        className="text-left w-full px-2 py-3 rounded-lg hover:bg-slate-800 aria-pressed:bg-slate-700">
        <span className="block text-xs text-teal-300">{h.incident?'Incident #'+h.incident:'General chat'}</span>
        <span className="block text-sm truncate">{h.question}</span></button>
        <button type="button" disabled={busy} aria-label={'Delete chat: '+h.question.slice(0,60)}
          className="text-xs rounded-md p-2 hover:underline disabled:opacity-50" style={{color:'var(--danger)'}}
          onClick={()=>removeChat(h)}>Delete</button>
      </div>)}</div>
    </aside>
    <div className="timeline-card min-w-0 p-5">
      <div className="flex flex-wrap gap-3 justify-between items-center">
        <h1 className="text-2xl font-semibold">TraceX Copilot</h1>
        <select aria-label="Chat mode" value={mode} disabled={busy||!!thread} onChange={e=>{setMode(e.target.value);write('');fail('')}} className="bg-slate-900 p-2 rounded-lg border border-slate-600">
          <option value="general">General chat · Groq</option>
          <option value="soc">SOC analyst · Groq</option>
          <option value="local">Local evidence lookup</option>
        </select>
        {!general&&<select className="bg-slate-900 p-2 max-w-full rounded-lg border border-slate-600" aria-label="Incident" disabled={busy||!!thread}
          value={incident} onChange={e=>select(e.target.value)}>
          {cases.map(c=><option value={c.id} key={c.id}>#{c.id} · {c.title}</option>)}
        </select>}
      </div>
      <p className="text-sm my-3 text-slate-400">{mode==='local'?'Local lookup only. No messages leave this computer.':'GPT-OSS 20B on Groq receives your question and up to three recent exchanges. '+(general?'No incident data is attached.':'Only incident categories and counts are attached.')+' Keep sensitive details out of your questions.'} Chats are saved locally.</p>
      <div ref={pane} role="log" className="h-[40vh] min-h-56 overflow-auto my-4 pr-2">
        {!turns.length&&!busy&&<div className="banner text-center p-8 rounded-xl"><h2 className="font-semibold text-xl">{general?"How can I help?":"Review an incident"}</h2><p className="text-slate-300 mt-2">Choose a question below or type your own.</p></div>}
        {turns.map((t,i)=><div key={i} className="whitespace-pre-wrap break-words text-sm leading-relaxed">
          <p className="ml-auto w-fit max-w-[85%] rounded-xl bg-teal-900 px-4 py-3">{t.question}</p>
          <div className="my-4"><strong className="text-teal-300">{t.mode==='local'?'TraceX · Local':'Groq'}</strong><Markdown value={t.answer}/></div>
        </div>)}
        {busy&&<p className="animate-pulse text-teal-300">Working…</p>}
      </div>
      <div className="flex flex-wrap gap-2">{(general?["What is a SOC?","Explain SIEM in Hindi","Help me prepare for an interview"]:prompts).map(p=><button key={p} disabled={busy||(!general&&!incident)} onClick={()=>write(p)} className="text-xs border border-slate-600 rounded-full px-3 py-2 hover:text-teal-300">{p}</button>)}</div>
      {error&&<p role="alert" className="text-amber-200 my-3">{error}</p>}
      <form className="flex gap-2 mt-4" onSubmit={e=>{e.preventDefault();send(question)}}>
        <textarea disabled={busy} maxLength={2000} rows={2} className="min-w-0 grow rounded-lg p-3 border border-slate-600 bg-slate-950" placeholder={general?"Ask a question…":"Ask about this incident…"} aria-label="Question" value={question} onChange={e=>write(e.target.value)}
          onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();send(question)}}}/>
        <button disabled={busy||!question.trim()||(!general&&!incident)} className="rounded-lg px-5 bg-teal-300 text-slate-950 font-semibold disabled:opacity-50">{mode==='local'?'Ask':'Send to Groq'}</button>
      </form>
    </div>
  </section>
}

