"""Read only disposable fixtures. Never enumerate a real user's saved games."""
import sys,json,tempfile,os,base64,unittest,time,ctypes,threading
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import game,server
def fixture(seconds=3661,**fields):
 return json.dumps(dict(playerData=dict(silk=9,playTime=seconds,respawnScene='Bonetown',completionPercentage=12,scenesVisited=['Tut_01','Bonetown'],**fields))).encode()
class TestLink(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.root=Path(tmp.name);self.folder=self.root/'Hollow Knight Silksong'/'101'
  self.folder.mkdir(parents=True)
  self.a=self.folder/'user1.dat';self.b=self.folder/'user2.dat'
  self.a.write_bytes(fixture(hasDash=True));self.b.write_bytes(fixture(800,hasNeedolin=True))
  for k,v in [('defaults',[self.folder.parent]),('installation',True)]:
   patcher=patch.object(game,k,return_value=v);patcher.start();self.addCleanup(patcher.stop)
  self.db=server.Store(self.root);self.link=self.db.link
 def connect(self):
  v=self.link.action({'op':'connect','consent':True})
  return [s['id'] for s in v['slots']]
 def test_permissions(self):
  with patch.object(game,'slots',side_effect=AssertionError):
   self.link.refresh(True)
   for op in [dict(op='connect'),dict(op='select',id='a'),dict(op='connect',consent=1),dict(op='import',file='abc')]:
    with self.assertRaises(ValueError):self.link.action(op)
  self.assertFalse(self.link.state()['connected'])
 def test_switch(self):
  self.db.state['found']['untouched']=True
  (self.folder/'user3.dat.bak').write_bytes(fixture())
  first,second=self.connect()
  snapshot=lambda:self.link.state()['snapshot']
  self.link.action(dict(op='select',id=first))
  self.assertEqual(snapshot()['found'],['arts:swift-step'])
  self.assertEqual(snapshot()['seconds'],3661)
  self.link.action(dict(op='select',id=second))
  self.assertEqual(snapshot()['found'],['arts:needolin'])
  new=server.Store(self.root).link
  self.assertEqual(new.state()['selected'],second)
  self.assertEqual(new.state()['snapshot']['seconds'],800)
  self.b.unlink();self.link.refresh(True)
  self.assertEqual(snapshot()['seconds'],800)
  self.assertEqual(self.link.status,'Slot unavailable')
  self.b.write_bytes(fixture(70));self.link.refresh(True)
  self.assertEqual(snapshot()['seconds'],70);self.assertFalse(snapshot()['found'])
  self.link.action(dict(op='disconnect'))
  self.assertFalse(snapshot());self.assertTrue(self.db.state['found']['untouched'])
  self.assertEqual(self.a.read_bytes(),fixture(hasDash=True))
 def test_live(self):
  first,second=self.connect()
  self.link.action(dict(op='select',id=first))
  self.a.write_bytes(b'{"playerData":')
  self.link.refresh(True)
  self.assertEqual(self.link.state()['snapshot']['seconds'],3661)
  self.assertIn('busy',self.link.status)
  self.link.action(dict(op='auto',on=False))
  self.a.write_bytes(fixture(4123))
  self.link.next=0;self.link.refresh()
  self.assertEqual(self.link.state()['snapshot']['seconds'],3661)
  self.link.action(dict(op='auto',on=True))
  self.assertEqual(self.link.state()['snapshot']['seconds'],4123)
  self.a.write_bytes(fixture(4455));time.sleep(.8)
  self.link.next=0;self.link.refresh()
  self.assertEqual(self.link.state()['snapshot']['seconds'],4455)
  t=threading.Timer(.1,lambda:self.a.write_bytes(fixture(9123)));t.start()
  try:
   with self.assertRaises(ValueError):game.read_slot(self.a)
  finally:t.join()
 @unittest.skipUnless(os.name=='nt','Windows')
 def test_lock(self):
  token=self.connect()[0];self.link.action(dict(op='select',id=token))
  k=ctypes.windll.kernel32;k.CreateFileW.restype=ctypes.c_void_p
  h=ctypes.c_void_p(k.CreateFileW(str(self.a),0x80000000,0,None,3,0,None))
  self.assertNotEqual(h.value,ctypes.c_void_p(-1).value)
  try:self.link.refresh(True);self.assertIn('busy',self.link.status)
  finally:k.CloseHandle(h)
  self.link.refresh(True);self.assertEqual(self.link.status,'Synchronized')
 def test_fields(self):
  d=json.loads(fixture(defeatedMossMother=True,UnlockedFastTravel=True,UnlockedBelltownStation=True,Tools={'savedData':[{'Name':'Straight Pin','Data':{'IsUnlocked':True}}]},QuestCompletionData={'savedData':[{'Name':'Save the Fleas','Data':{'IsCompleted':True}}]}))
  d['sceneData']={'persistentBools':{'serializedList':[{'SceneName':'Crawl_02','ID':'Heart Piece','Value':True}]}}
  raw=json.dumps(d).encode();s=game.summary(raw)
  self.assertTrue({'boss:moss-mother-ruined-chapel','tools:straight-pin','bellway:1183-1215','wish:Save the Fleas','piece:8056df85aa7068c88f'}<=set(s['found']),s)
  self.assertEqual(s['completion'],12)
  self.connect()
  v=self.link.action(dict(op='import',file=base64.b64encode(raw).decode()))
  self.assertEqual(v['selected'],'import')
  for raw in [b'not a save',b'{}',fixture(-1),fixture(float('nan')),fixture(Tools=True),fixture(True)]:
   with self.assertRaises(ValueError):self.link.action(dict(op='import',file=base64.b64encode(raw).decode()))
  self.assertEqual(v,self.link.state())
 def test_no_slot(self):
  self.a.unlink();self.b.unlink()
  self.assertEqual(self.connect(),[])
  self.a.write_bytes(fixture());self.link.refresh(True)
  self.assertEqual(len(self.link.files),1)
if __name__=='__main__':unittest.main(verbosity=2)
