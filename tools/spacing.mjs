// Development only. Generate after a marker data change with node tools/spacing.mjs.
import {readFileSync,writeFileSync} from 'node:fs'
import {strict as assert} from 'node:assert'
import {spacing} from '../frontend/spacing.js'
const data=new URL('../data/',import.meta.url)
const rows=JSON.parse(readFileSync(new URL('markers.json',data),'utf8'))
const pins=rows.flatMap(m=>m.pos.map((site,n)=>{
 const [x,y]=m.display?.[n]?.point||site
 return {id:m.id,x,y,n}
})).sort((a,b)=>a.id<b.id?-1:a.id>b.id?1:a.n-b.n)
const table=spacing(pins,null,true)
const copy=pins.map(p=>({...p}))
const cold=spacing(pins),hot=spacing(copy,table)
for(const z of [.11,.28,.42,.65,1,1.85,2.5,4,7,17]){
 assert.equal(hot(z),cold(z))
 for(let i=0;i<pins.length;i++){
  assert.equal(copy[i].dx,pins[i].dx)
  assert.equal(copy[i].dy,pins[i].dy)
 }
}
writeFileSync(new URL('spacing.bin',data),table)
console.log('Verified cached offsets at 10 scales for',pins.length,'sites')
