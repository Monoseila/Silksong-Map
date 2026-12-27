"""Reproducible foreground navigation with no access to the user's profile or game.
Run python -B tests/performance.py [path-to-other-release] [--dpi2] [--wide].
"""
from pathlib import Path
import sys,tempfile,threading,statistics,math,json
from playwright.sync_api import sync_playwright
root=next((Path(k).resolve()for k in sys.argv[1:]if not k.startswith('--')),Path(__file__).resolve().parents[1])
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
 def probe(r):
  src=r.fetch().text().replace(' return {respawn(p)',""" window.perfAtlas={move,view,count:()=>hits.length,sites:()=>hits.map(h=>[h.x,h.y]),drag:(x,y)=>{drag={moved:true};setView(x,y,view.z);redraw(true)},stop:()=>{drag=null;redraw(true)}}
 return {respawn(p)""")
  src=src.replace(" function draw(now){"," function draw(now){window.paints++;")
  r.fulfill(content_type='text/javascript',body=src)
 p.route('**/atlas.js',probe)
 p.goto(url);p.wait_for_selector('.row');p.wait_for_timeout(600)
 print('Chrome',b.version,'viewport',w,h,'DPR',p.evaluate('devicePixelRatio'),flush=True)
 for name,scale in [('hover',.29),('pan',.29),('wheel',.29),('sweep',.29),('pan',.67),('wheel',.67),('pan',2)]:
  p.wait_for_timeout(480)
  result=p.evaluate("""async ([name,z])=>{
   const api=window.perfAtlas,el=document.querySelector('#pins'),tick=()=>new Promise(r=>requestAnimationFrame(r))
   api.move(1897.5,1118.5,z);await tick();await tick()
   const box=el.getBoundingClientRect(),x=box.left+box.width*.45,y=box.top+box.height*.6,sites=api.sites()
   const frames=[];window.paints=0
   let t=performance.now()
   for(let i=0;i<108;i++){
    if(name==='pan')api.drag(1897.5+Math.sin(i*.14)*105/z,1118.5+Math.sin(i*.19)*80/z)
    else if(name==='hover'){
     const pt=sites[i*53%sites.length]
     el.dispatchEvent(new PointerEvent('pointermove',{clientX:box.left+pt[0],clientY:box.top+pt[1]}))
    }else{
     const deltaY=name==='sweep'?(i%48<24?-32:32):(i%2?12:-12)
     el.dispatchEvent(new WheelEvent('wheel',{clientX:x,clientY:y,deltaY}))
    }
    await tick();const now=performance.now();if(i>=8)frames.push(now-t);t=now
   }
   const paints=window.paints
   api.stop();return {frames,paints,count:sites.length}
  }""",[name,scale])
  a=sorted(result['frames'])
  if scale==.29:assert result['count']==3694
  print(name,scale,result['count'],'paint',result['paints'],'p50/p95/avg/worst',*[round(t,2)for t in [statistics.median(a),a[94],statistics.mean(a),a[-1]]],flush=True)
 p.wait_for_timeout(600)
 times=p.evaluate("""async()=>{
  const api=window.perfAtlas,tick=()=>new Promise(requestAnimationFrame)
  api.move(1897.5,1118.5,.29);await tick();await tick()
  const samples=[]
  for(let i=0;i<8;i++){
   document.getElementById('hide').click();await tick();await tick()
   if(api.count()!==0)throw Error('Stale icons')
   const t=performance.now();document.getElementById('show').click();await tick()
   samples.push(performance.now()-t)
   if(api.count()!==3694)throw Error('Missing pins')
  }
  return samples
 }""")
 print('Show All p50 (click to completed animation callback)',round(statistics.median(times),2),flush=True)
 assert not errors,errors
 b.close();svc.shutdown();svc.server_close()
