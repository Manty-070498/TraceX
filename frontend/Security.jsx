import React,{useEffect,useState} from 'react'
import './security.css'

async function api(path,write=false){
  const r=await fetch('/api/'+path,{method:write?'POST':'GET',cache:'no-store'})
  if(r.status===401)location.replace('/login')
  if(!r.ok)throw Error('Request failed. Check permissions and refresh.')
  return r.json()
}

export function useInbox(){
  const [inbox,update]=useState(null)
  const [error,fail]=useState('')
  async function refresh(){
    try{update(await api('notifications'));fail('')}catch(e){fail(e.message)}
  }
  useEffect(()=>{refresh();const id=setInterval(refresh,15000);return ()=>clearInterval(id)},[])
  async function read(id){
    try{await api('notifications/read?notice='+encodeURIComponent(id),true);await refresh()}
    catch(e){fail(e.message)}
  }
  return {inbox,error,refresh,read}
}
export function Notifications({feed,go}){
  const {inbox,error,refresh,read}=feed
  return <section className="sec17"><header><h1>Notifications</h1><button onClick={refresh}>Refresh</button></header>
    <p>High and critical alerts, open high-risk incidents and case updates · Latest 50 with unread first</p>
    {error&&<p role="alert">{error}</p>}
    {inbox&&<h2>{inbox.unread} unread</h2>}
    {inbox?.items.map(n=><article key={n.notice}>
      <small>{n.target} · {n.severity} · {new Date(n.stamp).toLocaleString()}</small>
      <h2>{n.title}</h2><button onClick={()=>go(n.target)}>Open {n.target.toLowerCase()}</button>
      {n.seen?<span>Read</span>:<button onClick={()=>read(n.notice)}>Mark as read</button>}
    </article>)}
  </section>
}

export function Admin(){
  const [accounts,set]=useState({}),[audit,rows]=useState([]),[error,fail]=useState('')
  const [secret,show]=useState(null),[busy,wait]=useState(false)
  async function refresh(){
    try{set(await api('admin/access'));rows(await api('admin/audit'));fail('')}
    catch(e){fail(e.message)}
  }
  useEffect(()=>{refresh()},[])
  async function change(user,operation){
    if(accounts[user]&&!window.confirm('Invalidate the current password and sessions for '+user+'?'))return
    wait(true);show(null)
    try{
      const d=await api('admin/access/'+user+'/'+operation,true)
      if(d.password)show({user,password:d.password})
      await refresh()
    }catch(e){fail(e.message)}finally{wait(false)}
  }
  return <section className="sec17">
    <header><h1>Access & audit</h1><button onClick={refresh}>Refresh</button></header>
    <p>Administrator · analyst · Full workspace access</p>
    {error&&<p role="alert">{error}</p>}
    {secret&&<article><h2>Save the password for {secret.user}</h2>
      <p>Shown once. Keep it private and close this panel before taking screenshots.</p>
      <code>{secret.password}</code><button onClick={()=>show(null)}>Dismiss</button></article>}
    {Object.entries(accounts).map(([u,enabled])=><article key={u}>
      <h2>{u} · {enabled?'Enabled':'Disabled'}</h2>
      <p>View events, investigate, download incident reports and manage personal notifications{u==='responder'?' · Create and update cases':''}</p>
      <button disabled={busy} onClick={()=>change(u,'rotate')}>{enabled?'Reset password':'Enable account'}</button>
      {enabled&&<button disabled={busy} onClick={()=>change(u,'disable')}>Disable</button>}
    </article>)}
    <h2>Audit history · Latest 100 actions</h2>
    <article>{audit.map(a=><div className="audit17" key={a.id}>
      <time>{new Date(a.created).toLocaleString()}</time><b>{a.actor}</b><span>{a.action}</span><strong>{a.status}</strong>
    </div>)}</article>
  </section>
}

