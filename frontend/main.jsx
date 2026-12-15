import {Admin,Notifications,useInbox} from './Security.jsx'
import Investigate from './Investigate.jsx'
import Cases from './Cases.jsx'
import Shell from './Shell'
import Overview from './Overview'
import React,{useEffect,useState,useRef} from 'react'
import {createRoot} from 'react-dom/client'
import './style.css'
import './workspace.css'

import Logs from './Logs'
import Copilot from './Copilot'
import Timeline from './Timeline.jsx'
import Incidents from './Incidents'
function Dashboard(){
  const [identity,identify]=useState(null)
  const feed=useInbox()
  const [tab,setTab]=useState('Overview')
  function go(name){setTab(name);window.scrollTo(0,0)}
  const [rows,setRows]=useState([])
  const [busy,setBusy]=useState(false)
  const pending=useRef(false), account=useRef(null)
  async function refresh(){
    if(pending.current)return
    pending.current=true
    setBusy(true)
    let api='unavailable', db='unknown'
    try{
      const r=await fetch('/api/health',{cache:'no-store',signal:AbortSignal.timeout(8000)})
      const data=await r.json()
      if(r.ok){
        const session=await fetch('/api/session',{cache:'no-store',signal:AbortSignal.timeout(3500)}).catch(()=>null)
        if(session?.ok){const next=await session.json();if(account.current&&next.user!==account.current){location.reload();return}account.current=next.user;identify(next)}
        if(session?.status===401){location.replace('/login');return}
      }
      if(data.api==='online' && [200,503].includes(r.status)){
        api='online'
        db=data.database==='online' && r.ok?'online':'unavailable'
      }
    }catch{/* Network failure leaves database state unknown. */}
    setRows(old=>[{api,db,time:new Date().toLocaleTimeString()},...old].slice(0,30))
    pending.current=false
    setBusy(false)
  }
  useEffect(()=>{refresh();const id=setInterval(refresh,10000);return ()=>clearInterval(id)},[])
  const {api,db,time}=rows[0]||{api:'checking',db:'checking'}
  const tone=s=>s==='online'?'text-teal-300':s==='unavailable'?'text-amber-300':'text-slate-400'
  if(!identity)return <p role='status'>Checking workspace access… {api==='unavailable'?'Connection unavailable. Retrying…':''}</p>
  return <Shell identity={identity} unread={feed.inbox?.unread} tab={tab} go={go} online={api==='online'&&db==='online'}>
    {tab==='Overview'&&<Overview go={go}/>}
    {tab==='Notifications'&&<Notifications go={go} feed={feed}/>}
    {identity.role==='Administrator'&&tab==='Access & audit'&&<Admin/>}
    {identity.role==='Administrator'&&<div hidden={tab!=='Copilot'}><Copilot/></div>}
    {tab==='Timeline'&&<Timeline/>}
    {tab==='Investigate'&&<Investigate/>}
    {tab==='Cases'&&<Cases/>}
    {tab==='Incidents'&&<Incidents/>}
    <div hidden={tab!=='Security events'}><Logs visible={tab==='Security events'}/></div>
    <div hidden={tab!=='System health'}>
    <div className="flex flex-wrap items-center justify-between gap-4 mt-12 mb-6">
      <h1 className="text-3xl font-semibold">System health</h1>
      <button disabled={busy} onClick={refresh} className="cursor-pointer rounded-lg px-4 py-2 bg-teal-300 text-slate-950 font-semibold disabled:opacity-60">{busy?'Checking…':'↻  Check now'}</button>
    </div>
    <section className="banner p-7 rounded-2xl border border-slate-700">
      <h2 role="status" className="text-2xl font-medium">{!time?'Connecting…':api!=='online'?'API unreachable':db==='online'?'All systems operational':'Database unavailable'}</h2>
      <p className="text-slate-300 mt-2 text-sm">Last check {time||'—'} · Refreshes every 10 seconds</p>
      <div className="flex gap-1 mt-8" aria-label="Recent checks, newest on right">{Array.from({length:30},(_,i)=>{
        const r=rows[29-i]
        return <div key={i} title={r?r.time+' API '+r.api+' / DB '+r.db:'No check'} className={'h-9 flex-1 rounded-sm '+(!r?'bg-slate-700':r.db==='online'?'bg-teal-300':'bg-amber-300')}/>
      })}</div>
      <p className="text-xs mt-3 text-slate-300">Last 30 checks · Green indicates success · Amber indicates failure · Gray indicates no data</p>
    </section>
    {['FastAPI','PostgreSQL'].map((name,i)=>{
      const state=i?db:api
      return <div key={name} className="flex items-center justify-between py-6 border-b border-slate-800">
        <div><h3 className="font-semibold">{name}</h3><code className="text-slate-400 text-xs">{i?'tracex · SELECT 1':'GET /api/health'}</code></div>
        <span className={'capitalize '+tone(state)}>● {state}</span>
      </div>
    })}
    {db==='unavailable'&&<p className="mt-5">Check Docker Desktop and run <code>docker compose ps</code> in TraceX.</p>}
    <a href="/openapi.json" className="schema-link" target="_blank" rel="noreferrer">API schema</a>
  </div></Shell>
}
createRoot(document.getElementById('root')).render(<Dashboard/>)





