import React,{useState,useEffect} from 'react'
const labels={connected:'Connected',stale:'Heartbeat lost',stopped:'Stopped',unknown:'Unverified',reconnecting:'Reconnecting',error:'Status unavailable'}
function local(ts){return ts?new Date(ts).toLocaleString():'—'}
export default function Feed({selected,toggle}){
  const [status,set]=useState(null)
  useEffect(()=>{
    let active=true,timer
    async function poll(){
      try{
        const r=await fetch('/api/wazuh/status',{cache:'no-store',signal:AbortSignal.timeout(6000)})
        if(!r.ok)throw Error()
        const value=await r.json()
        if(active)set(value)
      }catch{
        if(active)set({state:'error',message:'Check the Phase 11 server.'})
      }finally{
        if(active)timer=setTimeout(poll,5000)
      }
    }
    poll()
    return ()=>{active=false;clearTimeout(timer)}
  },[])
  const connected=status?.state==='connected'
  return <section className="banner mt-5 rounded-xl border border-slate-700 p-5">
    <div className="flex flex-wrap gap-4 items-center justify-between">
      <h2 className="font-semibold">Wazuh reader <span className={connected?'text-teal-300':'text-amber-200'}> · {status?labels[status.state]:'Checking…'}</span></h2>
      <button onClick={toggle}>{selected?'Show all sources':'Show Wazuh alerts'}</button>
    </div>
    <div className="grid sm:grid-cols-3 gap-3 my-3 text-sm">
      <div><div className="text-slate-400">Last heartbeat</div>{local(status?.heartbeat)}</div>
      <div><div className="text-slate-400">Last alert received</div>{local(status?.received)}</div>
      <div><div className="text-slate-400">Reader alerts stored</div>{status?.total??'—'}</div>
    </div>
    <p className="text-sm text-slate-300">{status?.manager&&status.manager+' · '}{status?.message}{selected?' · Newest first':''}</p>
  </section>
}
