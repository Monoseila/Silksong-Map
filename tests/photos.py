"""Exercise the screenshot comparisons with an isolated database."""
import tempfile,sys,threading,json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import server
refs=json.loads((root/'tools/photo-refs.json').read_bytes())
ms={m['id']:m for m in json.loads((root/'data/markers.json').read_bytes())}
for code,r in refs.items():
 m=ms[r['id']];k=str(r['index'])
 assert m['locator'][k]==code
 assert m['confidence'][int(k)]=='Approximate'
 assert m.get('display',{}).get(k,{}).get('point',m['pos'][int(k)])==(r['refs'][0]['point'] if r['adjusted'] else r['previous'])
 assert all(server.validpoint(p['point'])for p in r['refs'])
with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
 svc=server.LocalServer(('127.0.0.1',0),server.Handler);svc.store=server.Store(Path(td))
 threading.Thread(target=svc.serve_forever,daemon=True).start()
 url='http://127.0.0.1:'+str(svc.server_port)
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page(viewport={'width':1440,'height':900});errors=[]
 p.on('pageerror',lambda ex:errors.append(str(ex)))
 p.set_default_timeout(5000)
 def audit(route):
  src=route.fetch().text().replace(' return {respawn(p)',' window.testRef=()=>reference; return {respawn(p)')
  route.fulfill(content_type='text/javascript',body=src)
 p.route('**/atlas.js',audit)
 p.goto(url);p.wait_for_selector('.row')
 for key,j in [('P126',0),('P114',2),('P140',1),('P072','previous')]:
  p.evaluate('k=>location.hash=k',key)
  # The previous hidden popup retains its buttons until the hashchange handler runs.
  p.locator('#popup').filter(has_text=key).wait_for(state='visible')
  p.wait_for_selector('#popup .photoJump',state='attached')
  assert key in p.inner_text('#popup')
  p.locator('#popup summary').first.click()
  p.locator('[data-photo="'+str(j)+'"]').click()
  r=refs[key]
  assert p.evaluate('testRef()')==(r['previous'] if j=='previous' else r['refs'][j]['point'])
 assert not errors,errors
 b.close();svc.shutdown();svc.server_close()
print('Compared',len(refs),'locators. Screenshot and previous-position buttons passed.')
