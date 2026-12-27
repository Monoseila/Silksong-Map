import unittest,sys,tempfile,shutil,subprocess,time,os,json,statistics
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import server as app
class Core(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.path=Path(tmp.name)
  self.db=app.Store(self.path)
 def test_data(self):
  read=lambda p:json.loads((root/p).read_bytes())
  ms=read('data/markers.json');ref=read('tools/reference.json');cats=read('data/categories.json')
  self.assertEqual(sum(sum(i.values()) for i in ref.values()),2253)
  self.assertEqual(len(ms),3032);self.assertEqual(len({i['id'] for i in ms}),len(ms))
  for g,keys in ref.items():self.assertTrue(set(keys)<=set(cats[g]))
  for m in ms:
   self.assertIn(m['cat'],app.BASE)
   self.assertEqual(len(m['pos']),1+len(m['other']))
   self.assertTrue(all(app.validpoint(p) for p in m['pos']))
   self.assertTrue(m['region'] and m['name'] and m['description'])
  for c,n in [('Lost Flea',30),('Spool Fragment',18),('Mask Shard',20),('Reelbug',60),('Silk Heart',3)]:
   self.assertEqual(sum(i['cat']==c for i in ms),n)
  self.assertEqual(next(m for m in ms if m['source']=='piece:0')['pos'][0],[685.9,1468.4])
  self.assertEqual(len(next(m for m in ms if m['id']=='tools:silkshot')['pos']),3)
  self.assertEqual(sum(bool(m['score']) for m in ms),130)
 def test_discoveries(self):
  import csv
  ms=json.loads((root/'data/markers.json').read_bytes())
  focus=['Lore','Easter Egg','Miscellaneous']
  added=[i for i in ms if i['id'].startswith('discover:')]
  self.assertEqual(len(added),131)
  self.assertTrue(all(not m['score'] for m in added))
  with (root/'reports/discovery.csv').open(encoding='utf-8-sig') as f:
   audit={(row['id'],int(row['site'])):row for row in csv.DictReader(f)}
  self.assertEqual(len(audit),280)
  for cat,total,confirmed in zip(focus,[97,6,158],[50,6,84]):
   matches=[i for i in ms if cat in [i['cat'],*i.get('also',[])]]
   self.assertEqual(len(matches),total)
   self.assertEqual(sum(i['confidence'].count('Confirmed') for i in matches),confirmed)
   for i in matches:
    self.assertEqual(len(i['confidence']),len(i['pos']))
    for n,level in enumerate(i['confidence']):
     self.assertEqual(audit[i['id'],n+1]['confidence'],level)
     self.assertIn(level,('Confirmed','Approximate'))
     if level=='Confirmed':self.assertNotIn(str(n),i.get('display',{}))
 def test_second_review(self):
  import csv
  ms=json.loads((root/'data/markers.json').read_bytes())
  ids={m['id']:m for m in ms}
  with (root/'reports/review_182.csv').open(encoding='utf-8-sig') as f:
   audit=list(csv.DictReader(f))
  self.assertEqual(len(audit),182)
  self.assertEqual(len({(r['id'],r['site']) for r in audit}),182)
  self.assertEqual(sum(r['confidence']=='Confirmed' for r in audit),79)
  for row in audit:
   item=ids[row['id']];n=int(row['site'])-1
   self.assertEqual(item['pos'][n],list(map(float,[row['source_x'],row['source_y']])))
   self.assertEqual(item['confidence'][n],row['confidence'])
  self.assertEqual(sum(bool(i.get('revealRefs')) for i in ms),62)
  for i in ms:
   for _,x,y in i.get('measuredLocal',{}).values():self.assertTrue(0<=x<=100 and 0<=y<=100)
   if i.get('revealRefs'):self.assertEqual(set(i['confidence']),{'Approximate'})
  self.assertEqual(sum(i['source'].startswith('discover:route:') for i in ms),9)
  self.assertEqual(sorted(len(i['pos']) for i in ms if i['source'].startswith('discover:platform:')),[2,3,3,3])
 def test_atlas(self):
  read=lambda p:json.loads((root/p).read_bytes())
  g=read('data/regions.json');a=read('reports/marker_audit.json')
  self.assertEqual(len(g['rooms']),537)
  self.assertEqual(len(g['portals']),1453)
  self.assertEqual(len(g['pairs']),654)
  self.assertEqual(len({r['id'] for r in a['originalReview']}),302)
  self.assertEqual(len(a['checklistOnly']),26)
  self.assertEqual(len(a['newMarkers']),55)
  self.assertEqual(len(a['offsetReview']),89)
  summary=read('reports/geometry.json')['summary']
  self.assertEqual(summary['lowestAgreement'],1.0)
  self.assertEqual(summary['uniqueEndpoints']+summary['unprojected']+3,summary['transitionRecords'])
  self.assertEqual(summary['renderableEndpoints']+summary['outsideFootprint'],summary['uniqueEndpoints'])
  self.assertTrue(all(r[6].startswith('M') and r[6].endswith('Z') for r in g['rooms']))
  for i,j in g['pairs']:
   u,v=g['portals'][i],g['portals'][j]
   self.assertEqual(u[:2],v[:2][::-1])
   self.assertLessEqual((u[3]-v[3])**2+(u[4]-v[4])**2,144)
  ms=read('data/markers.json')
  self.assertFalse(set(app.ALIASES).intersection(m['id'] for m in ms))
  self.assertEqual(set(m['cat'] for m in ms),app.BASE)
 def test_surfaces(self):
  g=json.loads((root/'data/regions.json').read_bytes())
  sites=json.loads((root/'reports/sites.json').read_bytes())['placements']
  self.assertEqual(len(sites),3694)
  self.assertEqual(sum(i['priorAlert']for i in sites),89)
  for layout in g['layouts']:
   self.assertEqual(len(set(g['surfaces'][i]['name'] for i in layout)),48)
   for i in layout:
    a=g['surfaces'][i]
    self.assertTrue(a['anchors'] and a['shape'].endswith('Z') and a['borders'])
  self.assertTrue(all(app.validpoint(i['display']) for i in sites))
  ids={m['id']:m for m in json.loads((root/'data/markers.json').read_bytes())}
  for i in sites:
   m=ids[i['id']];n=i['site']
   self.assertEqual(i['source'],m['pos'][n])
   self.assertEqual(i['display'],m.get('display',{}).get(str(n),{}).get('point',m['pos'][n]))
 def test_vendors(self):
  d=app.default();del d['late']
  old,new='shop:shakra:0','shakra:0'
  d.update(found={old:True,new:True},notes={old:'First',new:'Second'},undo=[dict(ids=[k],on=True) for k in (old,new)])
  self.db.progress.write_bytes(app.encode(dict(schema=2,rev=42,state=d)))
  store=app.Store(self.path)
  self.assertEqual(store.state['found'],{new:True})
  self.assertEqual(store.state['notes'],{new:'Second\n\nFirst'})
  for _ in range(2):app.migrate(dict(schema=2,state=d,timer=dict(seconds=0,paused=False)))
  self.assertFalse(d['late']);self.assertEqual(d['found'],{new:True})
  self.assertEqual(d['notes'],{new:'Second\n\nFirst'})
  self.assertEqual(d['undo'],[dict(ids=[new],on=True)])
 def test_continuity(self):
  d=self.db
  for n,pids in enumerate([set(),{7},{7,8},{8},set(),{9},None,{9},{9}]):d.tick(pids,n)
  self.assertEqual(d.t['seconds'],3)
  d.tick({9},100000);d.tick({9},-10)
  self.assertEqual(d.t['seconds'],3)
  d.adjust(dict(seconds=3,paused=True));d.tick({9},12);d.tick({9},13);self.assertFalse(d.running)
  d.adjust(dict(seconds=3,paused=False));d.tick({9},14);d.tick({9},15)
  self.assertEqual(d.t['seconds'],4)
  r=app.Store(self.path);r.tick({9},64);self.assertEqual(r.t['seconds'],4)
  r.tick(set(),65);self.assertFalse(r.running)
 def test_recovery(self):
  d=self.db;s=app.default();s['found']['absent:future']=True;d.save(s,0);d.backup()
  with self.assertRaises(ValueError):d.save(s,0)
  v=app.default();d.save(v,1)
  d.progress.write_text('{')
  r=app.Store(self.path);self.assertEqual(r.state,s);self.assertTrue(r.warning)
  r.save(v,r.rev)
  name=next(p.name for p in r.backups() if json.loads(p.read_text())['state']==s)
  r.route('/restore',dict(name=name,rev=r.rev))
  self.assertEqual(r.state,s)
  doc=r.snapshot();doc['schema']=1;doc['state']=dict(found={'lost':True})
  r.route('/import',dict(doc=doc,rev=r.rev))
  self.assertTrue(r.state['found']['lost'])
  self.assertEqual(app.Store(self.path).state,r.state)
 def test_interrupted_restore(self):
  d=self.db
  old=d.snapshot()
  old['state']['notes']['unknown-id']='Preserved'
  old['timer']['seconds']=123
  old['rev']=18
  app.atomic(d.pending,app.encode(old))
  r=app.Store(self.path)
  self.assertEqual(r.t['seconds'],123)
  self.assertEqual(r.rev,18)
  self.assertEqual(r.state['notes']['unknown-id'],'Preserved')
  self.assertFalse(r.pending.exists())
 def test_invalid(self):
  for v in [dict(custom=[{}]),dict(mode='??'),dict(view=dict(x=0,y=-1,z=1)),dict(cats=[dict(name='Bench',icon='pin',color='#ff0000')])]:
   with self.assertRaises((ValueError,KeyError)):app.validate({**app.default(),**v})
  with self.assertRaises(ValueError):self.db.route('/timer',dict(seconds=-2))
  with self.assertRaises(ValueError):self.db.route('/restore',dict(name='../server.py',rev=0))
 def test_windows(self):
  if os.name!='nt':self.skipTest('Windows only')
  if not (root/'runtime/python.exe').exists():self.skipTest('Requires optional embedded Windows runtime')
  temp=self.path/'dummy';shutil.copytree(root/'runtime',temp)
  dummy=temp/app.GAME
  shutil.copyfile(temp/'python.exe',dummy)
  p=subprocess.Popen([str(dummy),'-c','import time;time.sleep(25)'],creationflags=subprocess.CREATE_NO_WINDOW)
  try:
   time.sleep(.38);self.assertIn(p.pid,app.detect())
   ts=[]
   for i in range(30):
    start=time.perf_counter();app.detect();ts.append((time.perf_counter()-start)*1000)
   print('Median process scan ms',round(statistics.median(ts),2))
   self.db.tick(app.detect(),app.awake());time.sleep(1);self.db.tick(app.detect(),app.awake())
   self.assertGreater(self.db.t['seconds'],.8)
  finally:p.kill();p.wait()
  self.assertNotIn(p.pid,app.detect())
if __name__=='__main__':unittest.main(verbosity=2)
