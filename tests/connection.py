"""End-to-end auto-sync with disposable local files only."""
import tempfile,sys,json,threading,urllib.request,urllib.error,time
from pathlib import Path
from unittest.mock import patch
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import game,server
from test_game import fixture
with tempfile.TemporaryDirectory() as td,patch.object(game,'defaults',return_value=[Path(td)]),patch.object(game,'installation',return_value=True),sync_playwright() as pw:
 w=Path(td);f=w/'user1.dat';f.write_bytes(fixture(hasDash=True))
 f2=w/'user2.dat';f2.write_bytes(fixture(30,hasNeedolin=True))
 db=server.Store(w);stop=threading.Event()
 svc=server.LocalServer(('127.0.0.1',0),server.Handler);svc.store=db
 for fn,args in [(svc.serve_forever,()),(db.watch,(stop,))]:threading.Thread(target=fn,args=args,daemon=True).start()
 url='http://127.0.0.1:'+str(svc.server_port)
 for headers in [{},{'X-Atlas':'local','Origin':'https://example.org'},{'X-Atlas':'local','Sec-Fetch-Site':'cross-site'}]:
  try:urllib.request.urlopen(urllib.request.Request(url+'/game',headers=headers));raise AssertionError()
  except urllib.error.HTTPError as err:assert err.code==403
 browser=pw.chromium.launch(channel='chrome',headless=True)
 p=browser.new_page(viewport={'width':1440,'height':900})
 p.set_default_timeout(12000)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(url);p.wait_for_selector('.row');p.wait_for_timeout(370)
 def expect(value):p.wait_for_function("v=>document.querySelector('#numbers').textContent===v+' / 3,032'",arg=str(value))
 def mark(name):
  p.fill('#search',name);p.keyboard.press('Enter');p.click('#mark');p.click('#popup .close')
 mark('Mask Shard');expect(1)
 p.click('#timer');p.click('#connect')
 p.wait_for_selector('#slots option:nth-child(3)',state='attached')
 p.select_option('#slots',index=1);p.wait_for_selector('#playTime:text("01:01:01")')
 p.click('#panel .close');mark('Cling Grip');expect(2)
 p.click('#timer');p.select_option('#slots',index=2);p.wait_for_selector('#playTime:text("00:00:30")');expect(1)
 p.select_option('#slots',index=1);p.wait_for_selector('#playTime:text("01:01:01")');expect(2)
 f.write_bytes(b'{"bad"')
 p.wait_for_selector('#linkStatus:text("unsupported")');expect(2)
 assert p.inner_text('#playTime')=='01:01:01'
 f.write_bytes(fixture(5540,hasDash=True,hasNeedolin=True))
 p.wait_for_selector('#playTime:text("01:32:20")');expect(3)
 p.click('#auto')
 p.wait_for_selector('#linkStatus:text("Auto sync off")')
 p.click('#disconnect');expect(1)
 assert not db.link.state()['snapshot']
 p.click('#panel .close')
 assert not errors,errors
 p.goto((root/'reports/locais-148.html').as_uri());assert p.locator('tbody tr').count()==148
 p.select_option('#filter','Aproximada');assert p.locator('tbody tr:visible').count()==140
 p.select_option('#filter','Confirmada');assert p.locator('tbody tr:visible').count()==8
 p.fill('#q','P017');assert p.locator('tbody tr:visible').count()==1
 print('Loopback guards, two isolated checklists, invalid read, background sync, offline recovery and directory OK')
 browser.close();stop.set();svc.shutdown();svc.server_close()
