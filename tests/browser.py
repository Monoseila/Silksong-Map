"""Run with Python 3.11+, Playwright and local Chrome. Uses only temporary profiles."""
import sys,tempfile,time,statistics,json,threading
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from playwright.sync_api import sync_playwright
import server
with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
 db=server.Store(Path(td))
 svc=server.LocalServer(('127.0.0.1',0),server.Handler);svc.store=db
 threading.Thread(target=svc.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(svc.server_port)
 browser=pw.chromium.launch(channel='chrome',headless=True)
 context=browser.new_context(viewport={'width':1440,'height':900})
 external=[];errors=[]
 def route(r):
  if r.request.url.startswith(url+'/'):r.continue_()
  else:external.append(r.request.url);r.abort()
 context.route('**/*',route)
 def start():
  page=context.new_page()
  page.set_default_timeout(4000)
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('response',lambda r:errors.append(str(r.status)+r.url) if r.status>=400 else None)
  t=time.perf_counter()
  page.goto(url);page.wait_for_selector('.row')
  page.evaluate('()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))')
  print('Navigation to two paint frames ms',round((time.perf_counter()-t)*1000))
  return page
 p=start()
 def click(k):p.locator(k).first.click()
 def text(k):return p.locator(k).first.inner_text()
 def wait():p.wait_for_timeout(355)
 def persisted(check):
  # A save queued behind an in-flight write can outlast a fixed animation wait.
  deadline=time.monotonic()+4
  while not check() and time.monotonic()<deadline:p.wait_for_timeout(40)
  assert check(), 'Pending change did not reach the temporary store'
 def search(name):
  p.fill('#search',name);click('#results .hit');wait()
 def shot(name):
  if '--screens' in sys.argv:
   wait();p.screenshot(path=root/'screenshots'/(name+'.png'))
 def expect(s):assert text('#numbers')==s,(s,text('#numbers'))
 expect('0 / 3,032')
 assert p.locator('.row').count()==75
 shot('Atlas')
 click('#hide')
 for cat,n in [('Easter Egg',6),('Miscellaneous',158),('Lore',97)]:
  selector='[data-cat="'+cat+'"]'
  click(selector);expect('0 / '+str(n));click(selector)
 click('[data-cat="Easter Egg"]')
 search('treadmill');assert 'Confirmed' in text('#popup')
 click('#mark');expect('1 / 6')
 click('#show');expect('1 / 3,032');click('#undo');expect('0 / 3,032')
 p.fill('#search','confirmed lore');assert p.locator('#results .hit').count()==50
 p.fill('#search','approximate lore');assert p.locator('#results .hit').count()==47
 p.fill('#search','diversos confirmadas');assert p.locator('#results .hit').count()==75
 search('confirmed curveclaw');assert 'Site 1 of 2' in text('#popup') and 'Confirmed' in text('#popup')
 click('#site');wait();assert 'Confirmed' in text('#popup') and 'Alternate pickup' in text('#popup')
 search('Bellhome spa');assert 'Approximate' in text('#popup') and 'from bottom' in text('#popup')
 shot('Bellhome')
 search('Sliding platform · middle')
 for j in [1,2,3]:
  assert 'Site '+str(j)+' of 3' in text('#popup') and 'stop '+str(j) in text('#popup')
  if j==1:click('#mark')
  click('#site');wait()
  assert 'Found' in text('#mark')
 click('#undo');expect('0 / 3,032')
 search('Boatbug ferry · Pharloom Bay');assert 'Confirmed' in text('#popup')
 shot('Ferry')
 search('Forge dispatch ledger');assert 'Confirmed' in text('#popup')
 shot('Lore')
 search('Trobbio’s red quill');assert 'Confirmed' in text('#popup')
 shot('Quill')
 search('The curse fights back')
 for n in [1,2,3]:
  assert 'Site '+str(n)+' of 3' in text('#popup') and 'Confirmed' in text('#popup')
  click('#site');wait()
 click('#popup .close');click('#fit');wait()
 click('#layers');shot('Geography');click('#fit');shot('World');click('#layers')
 click('#settings');p.select_option('#era','1');wait();assert db.state['late']
 p.select_option('#era','0');click('#achievements')
 assert p.locator('#ledger button').count()==56
 click('[data-award="achievement:steel-heart"]');expect('0 / 3,032')
 click('[data-award="achievement:liberated"]');expect('1 / 3,032')
 assert '2 of 56' in text('#achCount')
 click('#panel .close');click('#undo');click('#undo');expect('0 / 3,032')
 search('Wanderer Crest');assert 'Local reference' in text('#popup');click('#popup .close')
 print('Full dataset loaded')
 click('#required');expect('0 / 130')
 click('#hide');expect('0 / 0')
 click('[data-cat="Mask Shard"]');expect('0 / 20')
 search('Mask Shard');assert 'Bone Bottom' in text('#popup')
 shot('Marker');click('#mark');expect('1 / 20');assert text('#percent')=='5%'
 p.fill('#note','Test only');persisted(lambda:'Test only' in db.state['notes'].values())
 p.keyboard.press('Control+z');expect('1 / 20')
 click('#popup .close');p.keyboard.press('Control+z');expect('0 / 20');p.keyboard.press('Control+y');expect('1 / 20')
 click('[data-cat="Mask Shard"]');expect('0 / 0');click('[data-cat="Mask Shard"]');expect('1 / 20')
 p.fill('#search','fleas');expect('1 / 20');p.fill('#search','')
 wait();p.reload();p.wait_for_selector('.row');expect('1 / 20')
 assert db.state['view']['x']==685.9
 p.mouse.move(859,485);wait();assert 'Mask Shard' in text('#tip')
 before=p.locator('#pins').screenshot()
 p.mouse.click(859,485,button='right');wait();expect('0 / 20')
 after=p.locator('#pins').screenshot();assert before!=after
 p.mouse.click(859,485,button='right');wait();expect('1 / 20')
 p.mouse.click(859,485);assert 'Found' in text('#mark');click('#popup .close')
 p.mouse.move(980,430);p.mouse.wheel(0,-120);p.wait_for_timeout(850);assert db.state['view']['z']>3.35
 p.mouse.down();p.mouse.move(1100,440,steps=8);p.mouse.up();wait();assert db.state['view']['x']!=685.9
 expect('1 / 20')
 click('#show');expect('1 / 130')
 click('#fit');wait();shot('Completion')
 click('#all');expect('1 / 3,032');click('#menu');wait();assert not p.is_visible('aside');click('#menu')
 click('#full');wait();assert p.evaluate('!!document.fullscreenElement');click('#full')
 click('#settings');p.select_option('#version','legacy');click('#panel .close')
 click('#required');expect('1 / 124')
 click('#all');click('#add');p.mouse.click(850,430)
 p.fill('#name','My stash');p.fill('#notes','Saved text');click('#store')
 persisted(lambda:db.state['custom'] and db.state['custom'][0]['name']=='My stash')
 click('#mark');expect('2 / 3,033')
 click('#edit');p.fill('#name','My place');click('#store')
 click('#settings');click('#personal');click('#panel .hit');p.fill('#name','Route');click('#apply');click('#panel .close')
 persisted(lambda:db.state['custom'] and db.state['custom'][0]['cat']=='Route')
 click('#settings');click('#backup');p.wait_for_selector('#status:text("Backup saved.")')
 with p.expect_download() as f:click('#export')
 file=Path(td)/'export.json';f.value.save_as(file);assert json.loads(file.read_bytes())['state']==db.state
 click('#panel .close');p.on('dialog',lambda v:v.accept())
 search('My place');click('#edit');click('#delete');wait();expect('1 / 3,032')
 click('#settings');p.set_input_files('#file',file);p.wait_for_timeout(750);expect('2 / 3,033')
 click('#settings');click('#restore');click('#panel .hit');p.wait_for_timeout(700);expect('1 / 3,032')
 click('#timer');click('#legacy summary');p.fill('#elapsed','01:02:03');click('#adjust');wait();assert db.t['seconds']==3723
 click('#pause');wait();assert db.t['paused']
 click('#pause');wait();assert not db.t['paused']
 click('#reset');wait();assert db.t['seconds']==0;click('#panel .close')
 db.tick({99},1);db.tick({99},2);p.wait_for_selector('#timer.running')
 assert p.locator('#timer').evaluate('e=>getComputedStyle(e).color')=='rgb(255, 255, 255)'
 p.close();db.tick({99},3);db.tick(set(),4);p=start();expect('1 / 3,032')
 p.wait_for_timeout(300)
 assert text('#timer strong')=='Connect' and db.t['seconds']==2
 assert p.locator('#timer').evaluate('e=>getComputedStyle(e).color')=='rgb(126, 229, 170)'
 click('#required');click('#show');click('#fit')
 p.wait_for_timeout(1100);print('Recovery and controls passed')
 db.state['found']={i['id']:True for i in json.loads((root/'data/markers.json').read_bytes()) if i['score']}
 p.reload();p.wait_for_selector('.row');expect('124 / 124');assert text('#percent')=='100%'
 click('#progress');assert '100%' in text('#panel')
 click('#panel .close');click('#settings');p.select_option('#version','current');click('#panel .close')
 click('#progress');assert '106%' in text('#panel');click('#evolve');assert '107%' in text('#panel')
 click('#panel .close')
 click('#all');click('#show');click('#fit');wait()
 frame=p.evaluate("""async()=>{const out=[],el=document.querySelector('#pins');let t=performance.now();for(let i=0;i<45;i++){el.dispatchEvent(new WheelEvent('wheel',{clientX:840,clientY:450,deltaY:i%2?12:-12}));await new Promise(r=>requestAnimationFrame(r));let now=performance.now();out.push(now-t);t=now}return out}""")
 print('Full-map wheel frame intervals, median/p95 ms',round(statistics.median(frame),1),round(sorted(frame)[42],1))
 click('#hide');expect('0 / 0')
 click('[data-cat="Mask Shard"]');expect('20 / 20')
 p.fill('#search','Mask Shard');p.keyboard.press('Enter');wait()
 click('#popup .close');p.mouse.click(859,485);assert p.is_visible('#popup')
 click('#popup .close');click('#show');wait()
 # Every canvas hit has its own popup at every scale.
 p.mouse.move(859,485)
 for _ in range(3):p.mouse.wheel(0,150)
 p.wait_for_timeout(600)
 assert p.locator('#popup .hit').count()==0
 click('#hide');click('#required')
 click('#hide');click('[data-cat="Mask Shard"]');wait()
 search('Mask Shard');click('#popup .close')
 expect('20 / 20')
 p.mouse.click(859,485);click('#mark');wait();expect('19 / 20')
 click('#progress');assert '106%' in text('#panel')
 click('#panel .close')
 assert not errors and not external,(errors,external)
 print('No page errors or external requests')
 browser.close();svc.shutdown();svc.server_close()

