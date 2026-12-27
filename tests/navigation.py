"""Instrument only the test browser. Exercise the actual display and hit list."""
import tempfile,sys,threading,time,json,math
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import server
with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
 db=server.Store(Path(td))
 svc=server.LocalServer(('127.0.0.1',0),server.Handler);svc.store=db
 threading.Thread(target=svc.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(svc.server_port)
 browser=pw.chromium.launch(channel='chrome',headless=True)
 p=browser.new_page(viewport={'width':1440,'height':900})
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(5500)
 def audit(r):
  source=r.fetch().text()
  if '--fallback' in sys.argv:source=source.replace('let batch=makeBatch()','let batch=null')
  else:source=source.replace("getContext('webgl2',{","getContext('webgl2',{preserveDrawingBuffer:true,")
  r.fulfill(content_type='text/javascript',body=source.replace(' return {respawn(p)',""" window.inspectMap=()=>({diameter:radius*2,hits:hits.map(h=>[h.p.m.id+'#'+h.p.n,h.x,h.y,h.ox,h.oy]),count:pins.length,z:view.z,dx:view.x,dy:view.y,pitch,w:W,h:H})
 window.testCenter=(x,y,z)=>move(x,y,z)
 window.checkClicks=()=>hits.every(h=>hit(h.x,h.y)===h&&hit(h.x,h.y+tipOffset*radius)===h)
 window.checkStack=()=>hits.every((h,i)=>hits.indexOf(hit(h.x,h.y))>=i)
 window.checkSeparation=()=>hits.every((h,i)=>hits.slice(i+1).every(k=>
   Math.abs(h.x-k.x)>=radius*2.18||Math.abs(h.y-k.y)>=radius*2.84))
 return {respawn(p)"""))
 p.route('**/atlas.js',audit)
 p.goto(url);p.wait_for_selector('.row')
 def frame():
  p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(1))))")
  return p.evaluate("inspectMap()")
 def center(z,x=1897.5,y=1118.5):
  p.evaluate("v=>testCenter(...v)",[x,y,z]);return frame()
 def check_ink():
  missing=p.evaluate("""()=>{
   const gpu=document.querySelector('#markerBatch'),c=gpu||document.querySelector('#pins'),{hits,w,h}=inspectMap()
   let img
   if(gpu){
    const gl=gpu.getContext('webgl2')
    img=new Uint8Array(c.width*c.height*4)
    gl.readPixels(0,0,c.width,c.height,gl.RGBA,gl.UNSIGNED_BYTE,img)
   }else img=c.getContext('2d').getImageData(0,0,c.width,c.height).data
   return hits.filter(([key,x,y])=>x>=0&&y>=0&&x<w&&y<h&&
    !img[4*((gpu?c.height-1-Math.floor(y*c.height/h):Math.floor(y*c.height/h))*c.width+Math.floor(x*c.width/w))+3]).map(t=>t[0])
  }""")
  assert not missing,missing[:5]
 low=center(.001)
 check_ink()
 print('GPU',bool(p.locator('#markerBatch').count()),'Min',low['z'],len(low['hits']),low['count'])
 assert len(low['hits'])==low['count']==3694
 assert p.evaluate("checkStack()")
 assert all(abs(x-u)<1e-6 and abs(y+low['diameter']*.86-v)<1e-6 for _,x,y,u,v in low['hits'])
 assert len({(x,y) for _,x,y,*_ in low['hits']})<3694
 assert len({a[0]for a in low['hits']})==3694
 bx=p.locator('#pins').bounding_box()
 for h in low['hits'][::370]:
  p.mouse.click(h[1]+bx['x'],h[2]+bx['y'])
  p.wait_for_selector('#mark')
  assert not p.locator('#popup .hit').count()
  p.locator('#popup .close').click()
 for z in [.14,.2,.3,.5,.8,1,1.5,2.15,2.24,2.26,3,5,9,13,17]:
  fr=center(z,1183,1215)
  if fr['z']>=2.15:
   assert p.evaluate('checkClicks()'),z
   assert p.evaluate('checkSeparation()'),z
  else:assert p.evaluate("checkStack()"),z
  assert fr['count']==3694
  if z>=.5:check_ink()
 assert fr['z']==17
 for view in (low,fr):
  priorWidth=(11.1+4.9/(1+view['z']*1.6))*(1+.9/(1+3694/430))
  assert abs(view['diameter']-2*priorWidth)<1e-6
 normal=center(1)['diameter']
 assert low['diameter']>normal>fr['diameter']
 p.locator('#settings').click()
 p.locator('#pinSize').press('End')
 assert abs(frame()['diameter']/normal-1.5)<1e-5
 center(2.15,1183,1215);assert p.evaluate('checkStack()')
 center(3.225,1183,1215);assert p.evaluate('checkSeparation() && checkClicks()')
 center(1)
 assert p.evaluate("localStorage.getItem('pharloom.markerScale')")=='1.5'
 p.locator('#pinSize').press('Home')
 assert abs(frame()['diameter']/normal-.7)<1e-5 and p.locator('#pinValue').inner_text()=='70%'
 p.locator('#pinSize').evaluate("e=>{e.value=100;e.dispatchEvent(new Event('input'))}")
 p.locator('#panel .close').click()
 print('Stack order, tip positions, close head and tip clicks passed')
 center(.29);check_ink()
 # Toggling a large category keeps all other icons anchored in the overview.
 prior={h[0]:h[1:] for h in frame()['hits']}
 p.locator('[data-cat="Tool"]').click()
 reduced=frame();check_ink()
 assert 3000<reduced['count']<3694
 assert all(prior[row[0]]==row[1:]for row in reduced['hits'])
 p.locator('#show').click()
 assert frame()['count']==3694
 check_ink()
 print('Overview ink and large-filter reuse passed')
 center(1.3,1183,1215)
 p.mouse.move(780,440);p.mouse.down()
 def stable(a,b):
  x={r[0]:r[1:]for r in a['hits']}
  assert a['z']==b['z']
  for key,u,v,ox,oy in b['hits']:
   if key not in x:continue
   px,py,ax,ay=x[key]
   assert abs(u-ox-px+ax)<1e-7 and abs(v-oy-py+ay)<1e-7
   assert abs(u-px+(b['dx']-a['dx'])*a['z']-(b['w']-a['w'])/2)<1e-6
   assert abs(v-py+(b['dy']-a['dy'])*a['z']-(b['h']-a['h'])/2)<1e-6
 a=frame()
 for x,y in [(620,230),(1020,240),(1200,650),(440,650),(440,170),(780,440)]:
  p.mouse.move(x,y,steps=2);b=frame();stable(a,b);a=b
 p.mouse.up();p.wait_for_timeout(300);assert a==frame()
 p.set_viewport_size({'width':1220,'height':790});p.wait_for_timeout(400);stable(a,frame())
 p.mouse.down();p.mouse.wheel(0,-165);p.mouse.move(930,404,steps=4);p.mouse.wheel(0,-150);p.mouse.move(730,506,steps=5);p.mouse.up()
 p.wait_for_timeout(740);a=frame();assert a==frame() and a['z']>1.3
 p.mouse.wheel(0,180);p.locator('#hide').click();p.wait_for_timeout(550);assert frame()['count']==0
 p.locator('#show').click();assert frame()['count']==3694
 p.wait_for_timeout(500);p.reload();p.wait_for_selector('.row');assert frame()['count']==3694
 p.goto(url+'/#P017');p.wait_for_selector('#mark');assert 'Grindle' in p.inner_text('#popup') and 'P017' in p.inner_text('#popup')
 print('Pan, resize, scroll, drag during zoom, moving filters, refresh, locator and exact anchors passed')
 assert not errors,errors
 browser.close();svc.shutdown();svc.server_close()
