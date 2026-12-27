"""Fast wheel stress test. Temporary profile, real map. No game access.
Use python -B tests/zoom.py [release folder] [--dpi2] [--trace] [--wide] [--settled].
"""
from pathlib import Path
import sys,threading,tempfile,math,statistics
from playwright.sync_api import sync_playwright
root=next((Path(i).resolve() for i in sys.argv[1:] if not i.startswith('--')),Path(__file__).resolve().parents[1])
sys.path.insert(0,str(root))
import server
with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
 db=server.Store(Path(td))
 db.state['view'].update(x=1897.5,y=1118.5,z=.29)
 svc=server.LocalServer(('127.0.0.1',0),server.Handler);svc.store=db
 threading.Thread(target=svc.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(svc.server_port)
 b=pw.chromium.launch(channel='chrome',headless=True)
 w,h=(1920,1080) if '--wide' in sys.argv else (1440,900)
 p=b.new_page(viewport={'width':w,'height':h},device_scale_factor=2 if '--dpi2' in sys.argv else 1)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 def inspect(route):
  src=route.fetch().text()
  src=src.replace(' return {respawn(p)',""" window.camera={move,view,count:()=>pins.length,visible:()=>hits.length}
 return {respawn(p)""")
  if '--trace' in sys.argv:
   src=src.replace(' function draw(now){',' function draw(now){window.steps=[performance.now()];window.counts=[0,0];')
   src=src.replace(' function render(c,left,top,z,w,h,layout){',' function render(c,left,top,z,w,h,layout){if(window.counts)counts[0]++;')
   src=src.replace('if(art.tiles[size])return art.tiles[size]','if(art.tiles[size])return art.tiles[size];if(window.counts)counts[1]++')
   for line in ['  if(dirty)paint()','  pitch=layout(view.z)','  pitch=layout(view.z,rad*2)','  arrange();names(rad)','  drawPins(rad*8/3)','  drawPins(rad*3.2)','  lastTip=null;hover()']:
    src=src.replace(line,line+';steps.push(performance.now())')
  route.fulfill(content_type='text/javascript',body=src)
 p.route('**/atlas.js',inspect)
 p.goto(url);p.wait_for_selector('.row');p.wait_for_timeout(2000 if '--settled' in sys.argv else 600)
 print('Chrome',b.version,w,h,'DPR',p.evaluate('devicePixelRatio'),'delay (ms)',2000 if '--settled' in sys.argv else 600,flush=True)
 for mode in ['first','repeated','deep','reverse']:
  r=p.evaluate("""async mode=>{
   const el=document.getElementById('pins'),box=el.getBoundingClientRect(),tick=()=>new Promise(requestAnimationFrame)
   const x=box.left+box.width*.45,y=box.top+box.height*.6
   if(mode!=='first'){camera.move(1897.5,1118.5,.29);await tick();await tick()}
   const count=camera.count(),visible=camera.visible()
   let start=performance.now(),frames=[]
   const cycle=mode==='reverse'?7:mode==='deep'?18:24,delta=mode==='deep'?145:mode==='reverse'?107:32
   const n=mode==='first'?108:288
   for(let i=0;i<n;i++){
    const deltaY=i%(2*cycle)<cycle?-delta:delta
    el.dispatchEvent(new WheelEvent('wheel',{clientX:x,clientY:y,deltaY}))
    await tick()
    const now=performance.now(),s=window.steps||[]
    frames.push([now-start,camera.view.z,camera.visible(),...(window.counts||[]),...s.slice(1).map((v,i)=>v-s[i])])
    start=now
   }
   return {frames,count,visible}
  }""",mode)
  assert r['count']==r['visible']==3694,r['visible']
  rows=r['frames'];ts=sorted(row[0] for row in rows)
  qt=lambda q:round(ts[math.ceil(len(ts)*q)-1],2)
  print(mode,len(rows),'p50/p95/p99/max',qt(.5),qt(.95),qt(.99),qt(1),'over 16.7 / 33.3',sum(t>16.7 for t in ts),sum(t>33.3 for t in ts),'max zoom',round(max(row[1] for row in rows),2),flush=True)
  if '--trace' in sys.argv:
   costs=sorted(row[8] for row in rows)
   print('vectors, tiles',sum(row[3] for row in rows),sum(row[4] for row in rows),'pin draw p95 ms',round(costs[math.ceil(.95*len(costs))-1],2))
   for row in sorted(rows,reverse=True)[:4]:print('ms,z,visible,rebuilds,tiles,paint,spacing,labels,pins,hover',*[round(t,2)for t in row])
  p.wait_for_timeout(620)
 assert not errors,errors
 b.close();svc.shutdown();svc.server_close()
