import React from 'react'
import {blocks} from './markdown'
function inline(s){
  return s.split(/(\*\*[^*]+\*\*|\x60[^\x60]+\x60)/g).map((t,i)=>{
    if(i%2===0)return t
    return t.startsWith('**')?<strong key={i}>{t.slice(2,-2)}</strong>:<code key={i}>{t.slice(1,-1)}</code>
  })
}
export default function Markdown({value}){
  return <div className="md-answer">{blocks(value).map((b,i)=>{
    if(b.type==='table')return <div key={i} className="table-scroll"><table>
      <thead><tr>{b.header.map((s,k)=><th key={k}>{inline(s)}</th>)}</tr></thead>
      <tbody>{b.rows.map((r,j)=><tr key={j}>{r.map((s,k)=><td key={k}>{inline(s)}</td>)}</tr>)}</tbody>
    </table></div>
    if(b.type==='code')return <pre key={i}>{b.text}</pre>
    if(b.items){const List=b.type;return <List key={i}>{b.items.map((s,k)=><li key={k}>{inline(s)}</li>)}</List>}
    return b.type==='heading'?<h3 key={i}>{inline(b.text)}</h3>:<p key={i}>{inline(b.text)}</p>
  })}</div>
}
