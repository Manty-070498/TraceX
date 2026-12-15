import React,{useState,useEffect} from 'react'

export const messages={
  ready:'Ready for local review',
  disabled:'Local AI disabled. Run Phase-12-Local-AI.ps1 to enable it.',
  missing:'The selected local model is missing. Run Phase-12-Local-AI.ps1 -SetupAI.',
  offline:'Ollama is offline. Start the Ollama app.',
  memory:'Low free memory. Close unused apps and recheck.',
  busy:'Another review is running.',
  timeout:'Ollama timed out. The offline summary is still available.',
  invalid:'The model did not return usable references.',
  older:'Restart TraceX with Phase-12-Local-AI.ps1 to enable the local AI panel.',
  error:'Cannot reach the status endpoint.'
}
export function useLocalAI(){
  const [status,set]=useState(null)
  const [version,update]=useState(0)
  useEffect(()=>{
    let active=true,timer
    async function poll(){
      try{
        const r=await fetch('/api/ai/status',{cache:'no-store',signal:AbortSignal.timeout(4500)})
        const data=r.ok?await r.json():{state:r.status===404?'older':'error'}
        if(active)set(data)
      }catch{if(active)set({state:'error'})}
      finally{if(active)timer=setTimeout(poll,15000)}
    }
    poll()
    return ()=>{active=false;clearTimeout(timer)}
  },[version])
  return [status,()=>{set(null);update(v=>v+1)}]
}

export default function LocalAI({status,recheck}){
  return <aside className="banner my-5 p-4 rounded-xl border border-slate-700">
    <div className="flex justify-between gap-3 items-center">
      <h2 className="font-semibold">Local AI · {status?.model||'Ollama'}</h2>
      <button onClick={recheck} className="text-sm text-teal-300 underline">Recheck</button>
    </div>
    <p role="status" className={status?.state==='ready'?'text-teal-300':'text-amber-200'}>{status?messages[status.state]:'Checking local service…'}</p>
    <p className="text-sm text-slate-300 mt-1">{status?.free_mib!=null&&status.free_mib+' MiB available · '}Offline summaries remain available. Only finding categories and counts are shared with Ollama.</p>
  </aside>
}
