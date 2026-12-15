import test from 'node:test'
import assert from 'node:assert/strict'
import {createServer} from 'vite'
import React from 'react'
import {renderToStaticMarkup} from 'react-dom/server'

test('User and IP navigation hides stale responses before the next fetch',async()=>{
  const server=await createServer({configFile:false,server:{middlewareMode:true,hmr:false,watch:null},optimizeDeps:{noDiscovery:true}})
  try{
    const {InvestigationView}=await server.ssrLoadModule('/frontend/Investigate.jsx')
    const user={kind:'User',selected:'alex',query:'',offset:0,outcome:'All'}
    const render=(params,response)=>renderToStaticMarkup(React.createElement(InvestigationView,{params,response}))
    function payload(params,related){
      return {params,data:{profile:{identity:params.selected,signals:{}},related:{host:[],...related},incidents:[],events:[]}}
    }
    for(const addr of ['192.0.2.10','198.51.100.8']){
      const ip={...user,kind:'IP',selected:addr}
      const a=payload(user,{ip:[{name:addr,total:1}]})
      const b=payload(ip,{account:[{name:'alex',total:1}]})
      assert.ok(render(user,a).includes(addr))
      assert.match(render(ip,a),/Loading activity/)
      assert.match(render(ip,b),/Related users/)
      assert.match(render(user,b),/Loading activity/)
      assert.match(render(user,a),/Related IP addresses/)
    }
  }finally{await server.close()}
})
