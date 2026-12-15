const cells=line=>line.trim().replace(/^\||\|$/g,'').split('|').map(x=>x.trim())
export function blocks(value){
  const lines=value.replace(/\r/g,'').split('\n')
  const result=[]
  let i=0
  while(i<lines.length){
    const s=lines[i++].trim()
    if(!s)continue
    if(s.startsWith('~~~')||s.startsWith(String.fromCharCode(96).repeat(3))){
      const code=[]
      while(i<lines.length&&!lines[i].trim().startsWith(s.slice(0,3)))code.push(lines[i++])
      i++
      result.push({type:'code',text:code.join('\n')})
    }else if(s.includes('|')&&lines[i]?.includes('|')&&cells(lines[i]).every(x=>/^:?-{2,}:?$/.test(x))){
      i++
      const rows=[]
      while(i<lines.length&&lines[i].includes('|'))rows.push(cells(lines[i++]))
      result.push({type:'table',header:cells(s),rows})
    }else if(/^[-*+] /.test(s)||/^\d+[.)] /.test(s)){
      const mark=/^[-*+] /.test(s)?/^[-*+] /:/^\d+[.)] /
      const items=[s.replace(mark,'')]
      while(i<lines.length&&mark.test(lines[i].trim()))items.push(lines[i++].trim().replace(mark,''))
      result.push({type:/^\d/.test(s)?'ol':'ul',items})
    }else if(/^#{1,6} /.test(s)){
      result.push({type:'heading',text:s.replace(/^#+ /,'')})
    }else if(!/^---+$/.test(s))result.push({type:'p',text:s})
  }
  return result
}
