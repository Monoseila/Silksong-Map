from pathlib import Path
import json,sys,threading,tempfile,statistics,time,math
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import server
work=root/'screenshots'
td=tempfile.TemporaryDirectory()
db=server.Store(Path(td.name))
svc=server.LocalServer(('127.0.0.1',0),server.Handler);svc.store=db
threading.Thread(target=svc.serve_forever,daemon=True).start()
url='http://127.0.0.1:'+str(svc.server_port)
pw=sync_playwright().start()
browser=pw.chromium.launch(channel='chrome',headless=True)
p=browser.new_page(viewport={'width':1440,'height':900})
errors=[]
p.on('pageerror',lambda e:errors.append(str(e)))
p.set_default_timeout(5000)
def inspect_fishing(route):
 src=route.fetch().text()
 route.fulfill(content_type='text/javascript',body=src.replace('  arrange();names(rad)','  arrange();names(rad);window.fishingPoints=hits.filter(h=>Math.abs(h.ox-W/2)<.01 && Math.abs(h.oy-H/2)<.01).map(h=>[h.x+el.getBoundingClientRect().left,h.y+el.getBoundingClientRect().top])'))
p.route('**/atlas.js',inspect_fishing)
click=lambda k:p.locator(k).first.click()
wait=lambda ms=300:p.wait_for_timeout(ms)
def show(x,y,z,bare=True,cats=None):
 wait(300)
 db.state['view']=dict(x=x,y=y,z=z)
 if cats!=None:db.state['hidden']['all']=[k for k in server.BASE if k not in cats]
 p.goto(url);p.wait_for_selector('.row')
 if bare:click('#layers')
 p.mouse.move(70,34);wait()
def shot(name):
 if '--screens' not in sys.argv:return
 wait(180);p.screenshot(path=work/(name+'.png'))

geo=json.loads((root/'data/regions.json').read_bytes())
marks=json.loads((root/'data/markers.json').read_bytes())
sites=json.loads((root/'reports/sites.json').read_bytes())['placements']
def region():return p.locator('#region').text_content()
def search(q):
 p.fill('#search',q);click('#results .hit');wait()
def strike(cat):
 return p.locator('[data-cat="'+cat+'"] .categoryName').evaluate("e=>getComputedStyle(e).textDecorationLine")=='line-through'
def vis(a):return p.locator(a).first.is_visible()
for late in (False,True):
 db.state['late']=late
 show(1897.5,1118.5,.285)
 for k in geo['layouts'][late]:
  a=geo['surfaces'][k];x,y=a['anchors'][0][:2]
  p.mouse.move(round(859+(x-1897.5)*.285),round(485+(y-1118.5)*.285));p.wait_for_timeout(25)
  assert region()==a['name'],(late,a['name'],region())
 p.mouse.move(300,108);assert region()=='—'
 p.mouse.move(50,20);assert region()=='—'
print('48/48 area hovers in each Act layout')
missing=p.evaluate("""([geo,sites])=>{const c=document.createElement('canvas').getContext('2d'),a=geo.surfaces.map(s=>[s.bounds,new Path2D(s.shape)]);return sites.filter(r=>{let [x,y]=r.display;return !a.some(([[u,v,w,h],q])=>x>=u&&x<=u+w&&y>=v&&y<=v+h&&c.isPointInPath(q,x,y,'evenodd'))}).map(i=>[i.id,i.scene,i.status,i.priorAlert])}""",[geo,sites])
print('Out of either layout',len(missing),'prior alert misses',sum(i[-1] for i in missing))
assert len(missing)==10 and all(r[2]=='Unmapped Surface' and not r[-1] for r in missing),missing
db.state['late']=False
show(3343,730,2.2)
p.mouse.move(1110,350);assert region()=="Scourer's Fort";shot('Fort')
p.mouse.move(872,473);assert region()=='—',region()
p.mouse.move(1100,335)
p.mouse.wheel(0,-120);wait(85);assert region()=="Scourer's Fort"
wait(650)
v=db.state['view'];gap=math.hypot(v['x']+241/v['z']-(3343+241/2.2),v['y']-150/v['z']-(730-150/2.2))
assert gap<.001,gap
print('Cursor lock error in world units',gap)
show(3215,839,10);p.mouse.move(961,272);shot('Curves')
show(585,1450,2.3);p.mouse.move(760,470);assert region()=='Bone Bottom'
p.mouse.move(447,503);assert region()=='Bonegrave',region()
p.mouse.move(760,470);shot('Regions')
p.mouse.down();p.mouse.move(880,485,steps=14);p.mouse.up();wait(400);assert region()=='Bone Bottom'
show(1368,523,1.5);p.mouse.move(878,348);shot('Citadel')
show(2208.75,1532.25,5.8,False,['Reelbug','Fishing Spot','Fishing Treasure'])
p.mouse.move(90,31);shot('Fishing')
fish=[]
spots=p.evaluate('fishingPoints')
assert len(spots)>=8,len(spots)
for x,y in spots:
 p.mouse.move(x,y);wait(70)
 assert vis('#tip'),(x,y)
 fish.append(p.locator('#tip').inner_text())
assert len(set(fish))==len(spots),fish
for i in [0,7]:
 p.mouse.click(*spots[i],button='right');wait(150)
assert p.locator('#numbers').inner_text().startswith('2 / ')
click('#undo');click('#undo');wait()
show(685.9,1468.4,5.2,False,server.BASE);shot('Dense')
show(2098.75,1115.75,6,False,['Tool'])
p.mouse.click(859,485);assert 'Threefold Pin' in p.locator('#popup').inner_text()
assert 'Original XY' in p.locator('#popup').inner_text();p.mouse.move(150,90);shot('Threefold')
click('#popup .close')
show(1608.8,419.4,5,False,['Tool']);p.mouse.click(859,485)
assert 'Voltvessels' in p.locator('#popup').inner_text();p.mouse.move(150,90);shot('Voltvessels')
click('#popup .close')
show(1285.3,1847.7,4,False,server.BASE)
search('Arcane Egg');click('#mark');click('#popup .close')
p.locator('[data-cat="Arcane Egg"]').scroll_into_view_if_needed()
assert strike('Arcane Egg')
click('[data-cat="Arcane Egg"]');assert strike('Arcane Egg')
click('[data-cat="Arcane Egg"]')
click('#undo');assert not strike('Arcane Egg')
click('#redo');assert strike('Arcane Egg')
wait(450)
p.reload();p.wait_for_selector('.row');assert strike('Arcane Egg')
p.locator('#categories').evaluate("el=>el.scrollTop=el.querySelector('[data-cat=\"Arcane Egg\"]').offsetTop-el.offsetTop-113")
p.mouse.move(15,36);shot('Complete')
click('#undo');assert not strike('Arcane Egg')
# Simulate near-complete collection to test a hidden child of a group.
wait(400)
db.state['found']={i['id']:True for i in marks if i['cat'] in ('Fishing Spot','Fishing Treasure')}
db.state['hidden']['all']=['Fishing Spot']
p.reload();p.wait_for_selector('.row')
parent='[data-group="Fishing"] h3'
assert 'complete' in p.locator(parent).get_attribute('class')
click(parent+' button');click(parent+' button')
assert strike('Fishing Spot') and strike('Fishing Treasure')
wait(550)
del db.state['found'][next(m['id']for m in marks if m['cat']=='Fishing Spot')]
p.reload();p.wait_for_selector('.row')
assert not strike('Fishing Spot') and not p.locator(parent+'.complete').count()
wait(500)
db.state['found']={m['id']:True for m in marks if m['score']}
db.state['mode']='required'
p.reload();p.wait_for_selector('.row')
assert strike('Tool') and strike('Mask Shard')
assert p.locator('.group h3.complete').count()==p.locator('.group').count()
click('#all');assert not strike('Tool')
print('Complete rows, groups, hidden children, undo, redo, both modes, persistence OK')
assert not errors,errors
browser.close();svc.shutdown();svc.server_close();pw.stop()

