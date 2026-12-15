import {scaleUtc,utcFormat} from 'd3'

export const colors={Low:"#88d8ff",Medium:'#f5cd71',High:'#ffa66b',Critical:'#ff8297',Unknown:'#a0b2cb'}
export function severity(e){
  if(e.wazuh)return e.wazuh.severity
  switch(e.activity){
    case 'Failed login': return 'Medium'
    case 'Unusual successful login':
    case 'Suspicious PowerShell activity': return 'High'
    case 'Administrator group change':
    case 'Unusual outbound transfer': return 'Critical'
    default: return 'Unknown'
  }
}
export const clock=utcFormat('%H:%M:%S')
export const date=utcFormat('%d %b %Y')
export function filterEvents(events,account,user,ip){
  return events.filter(e=>account.toLowerCase().includes(user.trim().toLowerCase()) &&
    (!ip || (ip==='missing'?!e.ip:e.ip===ip)))
}
export function layout(events,shown,width){
  const start=Date.parse(events[0].time),end=Date.parse(events.at(-1).time)
  const scale=scaleUtc().domain([start,end===start?start+1000:end]).range([34,width-34])
  const ticks=scale.ticks(Math.max(2,Math.floor(width/130)))
  const sources=[...new Set(events.map(e=>e.source))]
  let y=42
  const lanes=sources.map(source=>{
    const top=y, ends=[]
    const dots=shown.filter(e=>e.source===source).map(e=>{
      const x=scale(new Date(e.time))
      const free=ends.findIndex(end=>x-end>=38)
      const row=free<0?ends.length:free
      ends[row]=x
      return {e,x,row}
    })
    const height=Math.max(1,ends.length)*38+26
    for(const dot of dots)dot.y=top+height/2+(dot.row-(ends.length-1)/2)*38
    y+=height
    return {source,top,height,dots}
  })
  return {ticks,scale,lanes,height:y}
}
