import React,{useEffect,useState} from 'react'
import Icon from './Icon'

export default function Shell({identity,unread,tab,go,online,children}){
  const [mini,collapse]=useState(()=>localStorage.getItem('tx-sidebar')==='small')
  const [drawer,toggle]=useState(false)
  const [light,theme]=useState(()=>localStorage.getItem('tx-theme')==='light')
  const [now,tick]=useState(new Date())
  useEffect(()=>{
    document.documentElement.dataset.theme=light?'light':'dark'
    localStorage.setItem('tx-theme',light?'light':'dark')
  },[light])
  useEffect(()=>{
    const close=e=>{if(e.key==='Escape')toggle(false)}
    window.addEventListener('keydown',close)
    const t=setInterval(()=>tick(new Date()),1000)
    return ()=>{clearInterval(t);window.removeEventListener('keydown',close)}
  },[])
  function item(name){
    return <button key={name} title={name} aria-label={name} aria-current={name===tab?'page':undefined} onClick={()=>{go(name);toggle(false)}}>
      <Icon name={name==='Cases'?'Incidents':name}/><span>{name}</span>{name==="Notifications"&&unread>0&&<em>{unread}</em>}</button>
  }
  return <div data-role={identity.role} className={'workspace '+(mini?'compact ':'')+(drawer?'drawer':'')}>
    {drawer&&<button className="scrim" aria-label="Close menu" onClick={()=>toggle(false)}/>}
    <aside className="rail">
      <div className="nameplate"><svg width="32" height="32" viewBox="0 0 32 32" fill="none" stroke="currentColor" strokeWidth="5"><path d="M3 4L13 16 3 28M29 4L19 16 29 28"/></svg><span>Trace<b>X</b></span></div>
      <nav aria-label="Workspace">
        <small>Workspace</small>
        {['Overview','Security events','Incidents','Cases','Investigate','Timeline','Notifications'].map(item)}{identity.role==='Administrator'&&item('Copilot')}
        <small>Platform</small>{identity.role==='Administrator'&&item('Access & audit')}{item('System health')}
      </nav>
      <div className="rail-end">
        <div className="identity"><b>{identity.user.slice(0,2).toUpperCase()}</b><span>{identity.user}<em>{identity.role}</em></span></div>
        <form action="/logout" method="post"><button title="Sign out" aria-label="Sign out"><Icon name="exit"/><span>Sign out</span></button></form>
      </div>
    </aside>
    <div className="desk">
      <header className="bar">
        <button className="desktop-toggle" onClick={()=>{collapse(!mini);localStorage.setItem('tx-sidebar',mini?'wide':'small')}} aria-label="Toggle sidebar"><Icon name="panel"/></button>
        <button className="mobile-toggle" onClick={()=>toggle(!drawer)} aria-label="Open navigation"><Icon name="menu"/></button>
        <span className="crumb">Security operations <i>/</i></span><b>{tab}</b>
        <span className="spacer"/>
        <time><Icon name="clock" size={15}/>{now.toISOString().slice(11,19)} UTC</time>
        <button className="connection" onClick={()=>go('System health')}><i className={online?'lit':''}/>{online?'Online':'Check health'}</button>
        <button aria-label={light?'Use dark theme':'Use light theme'} title="Toggle theme" onClick={()=>theme(!light)}><Icon name={light?'moon':'sun'}/></button>
      </header>
      <main className="page">{children}</main>
    </div>
  </div>
}
