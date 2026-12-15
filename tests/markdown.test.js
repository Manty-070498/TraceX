import test from 'node:test'
import assert from 'node:assert/strict'
import {blocks} from '../frontend/markdown.js'
test('Copilot tables, headings, bullets and numbered lists',()=>{
  const parts=blocks('## Notes\n| Label | Count |\n| --- | ---: |\n| Test | 2 |\n\n- Check\n- Verify\n1. Confirm')
  assert.deepEqual(parts.map(p=>p.type),['heading','table','ul','ol'])
  assert.deepEqual(parts[1].rows,[['Test','2']])
})
test('HTML stays as plain text and preformatted content is preserved',()=>{
  const parts=blocks('<script>alert(1)</script>\n~~~\n  data\n~~~')
  assert.equal(parts[0].type,'p')
  assert.equal(parts[1].text,'  data')
})
