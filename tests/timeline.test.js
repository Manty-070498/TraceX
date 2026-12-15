import test from 'node:test'
import assert from 'node:assert/strict'
import {layout,filterEvents,severity,clock} from '../frontend/timeline.js'
const events=[0,9,180,300,480,720].map((s,i)=>({id:i,time:new Date(Date.UTC(2026,11,15,4,30,s)).toISOString(),
  source:i===3?'PowerShell':i===5?'Network':'Windows',ip:i===3?null:i===5?'198.51.100.8':'192.0.2.10'}))
test('nine seconds apart and simultaneous events remain selectable',()=>{
  for(const seconds of [0,9]){
    const rows=events.map(e=>({...e}))
    if(!seconds)rows[1].time=rows[0].time
    const {lanes}=layout(rows,rows,640)
    const [a,b]=lanes[0].dots
    assert.ok(Math.abs(a.y-b.y)>=38)
    assert.equal(lanes.length,3)
    assert.equal(lanes.flatMap(l=>l.dots).length,6)
  }
})
test('zoom spreads events while keeping UTC and full domain',()=>{
  const {scale,lanes}=layout(events,events,10240)
  const [a,b]=lanes[0].dots
  assert.ok(b.x-a.x>100)
  assert.equal(clock(scale.invert(b.x)),'04:30:09')
  assert.equal(severity({activity:'Failed login'}),'Medium')
})
test('account, IP, missing IP, empty and reset',()=>{
  const count=(user,ip)=>filterEvents(events,'alex',user,ip).length
  assert.equal(count('ALEx','192.0.2.10'),4)
  assert.equal(count('','missing'),1)
  assert.equal(count('other',''),0)
  assert.equal(count('',''),6)
})

test('Wazuh severity uses the mapped rule level',()=>{
  assert.equal(severity({activity:'Failed login',wazuh:{severity:'Low'}}),'Low')
})
