import React,{useState,useEffect} from 'react'
import './investigate.css'

const initial={kind:'User',query:'',selected:null,offset:0,outcome:'All'}
const utc=t=>new Date(t).toISOString().slice(0,19).replace('T',' ')
export default function Investigate(){
  const [params,set]=useState(initial),[response,result]=useState(null)
  const {selected}=params
  useEffect(()=>{
    const controller=new AbortController()
    const timer=setTimeout(async()=>{
      try{
        const r=await fetch('/api/investigate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(params),signal:controller.signal})
        if(r.status===401){location.replace('/login');return}
        if(!r.ok)throw Error(r.status===404?'Identity unavailable':'Could not load activity. Refresh to retry.')
        const d=await r.json()
        if(!controller.signal.aborted)result({params,data:d})
      }catch(e){if(!controller.signal.aborted)result({params,error:e.message})}
    },selected?0:200)
    return ()=>{clearTimeout(timer);controller.abort()}
  },[params])
  return <InvestigationView params={params} response={response} set={set}/>
}

export function InvestigationView({params,response,set}){
  // Never render a previous identity's payload during navigation or a late fetch.
  const current=response?.params===params?response:null
  const data=current?.data,error=current?.error
  const {kind,selected,query,offset,outcome}=params
  function open(k,v){set({...initial,kind:k,selected:v,query:k===kind?query:''});window.scrollTo(0,0)}
  const p=data?.profile
  const key=kind==='User'?'ip':'account'
  const other=kind==='User'?'IP':'User'
  return <section className="invest">
    <div className="ivrow"><h1>User & IP investigation</h1><button onClick={()=>set({...params})}>Refresh</button></div>
    <div className="ivrow">{['User','IP'].map(k=><button key={k} aria-pressed={kind===k} onClick={()=>set({...initial,kind:k})}>{k==='User'?'Users':'IP addresses'}</button>)}
      <input type="search" maxLength={2048} aria-label="Search identities" placeholder={kind==='User'?'Find a username':'Find an IPv4 or IPv6 address'} value={query} onChange={e=>set({...initial,kind,query:e.target.value})}/>
    </div>
    {selected&&<button onClick={()=>set({...initial,kind,query})}>← Back to results</button>}
    {error?<p role="alert">{error}</p>:!data?<p role="status">Loading activity…</p>:!p?<article>
      <h2>Observed {kind==='User'?'users':'IP addresses'}</h2>
      <p>Exact matches first, then high and critical risk. Scores reflect historical activity.</p>
      {!data.items.length&&<p>No identities match this search.</p>}
      {data.items.map(i=><button className="ivitem" key={i.identity} onClick={()=>open(kind,i.identity)}>
        <strong>{i.identity}</strong><span>{i.total} events · {i.failed} failed logins</span>
        <small>{utc(i.latest)} UTC</small><b data-risk={i.level}>{i.level} · {i.score}/100 →</b>
      </button>)}
    </article>:<>
      <article>
        <div className="ivrow"><h2>{p.identity}</h2><b data-risk={p.level}>{p.level} · {p.score}/100</b></div>
        <div className="ivstats">{[[p.total,'Events'],[p.failed,'Failed logins'],[p.successful,'Successful logins'],[data.related.host.length,'Hosts']].map(([n,label])=><div key={label}><strong>{n}</strong>{label}</div>)}</div>
        <details><summary>How this risk score works</summary>
          <p>The highest signal sets the score across all stored activity. A shared IP or a closed incident can raise it. Review the events before drawing conclusions.</p>
          {Object.entries(p.signals).map(([k,v])=><div key={k}>{k} · {v}/100</div>)}
          <p>Each failed login adds 10 points to its signal, capped at 60. Wazuh levels map to 10, 40, 60 or 80. Incident scores use the highest linked risk.</p>
        </details>
        <h3>Hosts</h3>{data.related.host.map(h=>h.name+' ('+h.total+')').join(', ')||'None recorded'}
        <h3>{other==='User'?'Related users':'Related IP addresses'}</h3>
        <div className="ivrow">{data.related[key].map(i=><button key={i.name} onClick={()=>open(other,i.name)} style={{textAlign:'left'}}>
          <strong>{i.name}</strong> · {i.total} {i.total===1?'event':'events'} ↗
          {i.activities?.map(a=><span key={a.activity} style={{display:'block',color:'var(--muted)'}}>{a.activity} × {a.total}</span>)}
        </button>)}{!data.related[key].length&&'None recorded'}</div>
        <h3>Linked incidents</h3>{data.incidents.map(i=><div key={i.id}>#{i.id} · {i.title} · {i.status} · Risk {i.risk}/100</div>)}{!data.incidents.length&&'None recorded'}
      </article>
      <article><h2>Activity timeline</h2><p>Event time in UTC · Newest first</p>
        <div className="ivrow">{['All','Failed','Successful'].map(v=><button key={v} aria-pressed={outcome===v} onClick={()=>set({...params,outcome:v,offset:0})}>{v==='All'?'All events':v+' logins'}</button>)}</div>
        {!data.events.length&&<p>No matching events.</p>}
        {data.events.map(e=><details className="ivline" key={e.id}><summary><time>{utc(e.occurred_at)}</time> {e.activity}</summary>
          <p>{e.source} · {e.host||'Unknown host'} · {e.account||'No username'} · {e.ip||'No IP'}</p>
          <p>Event #{e.id} · Evidence #{e.evidence_id} · {e.filename} · Row {e.row_number}</p>
          {e.rule_id&&<p>Wazuh rule {e.rule_id} · {e.severity}</p>}
        </details>)}
      </article>
    </>}
    {data&&(offset>0||data.more)&&<div className="ivrow"><button disabled={!offset} onClick={()=>set({...params,offset:offset-25})}>Previous</button>Page {1+offset/25}<button disabled={!data.more} onClick={()=>set({...params,offset:offset+25})}>Next</button></div>}
  </section>
}

