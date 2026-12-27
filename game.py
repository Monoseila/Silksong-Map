"""Read-only Windows save connection. No game process handles, directory paths or raw saves via HTTP."""
import os,sys,time,threading,hashlib,re,math,json,base64,ctypes as ct
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXE='Hollow Knight Silksong.exe'
LIMIT=6*1024*1024
SLOT=re.compile(r'user[1-4]\.dat',re.I)
ANCHORS=json.loads((ROOT/'data/respawn.json').read_bytes())
RULES=json.loads((ROOT/'data/game.json').read_bytes())
REGIONS={r[5].lower():r[4] for r in json.loads((ROOT/'data/regions.json').read_bytes())['rooms']}
def require(ok):
 if not ok:raise ValueError('Invalid save or selection')
def number(n):return type(n) in (int,float) and 0<=n<=1e10 and math.isfinite(n)
def unpack(raw):
 require(0<len(raw)<=LIMIT)
 if raw.removeprefix(b'\xef\xbb\xbf').lstrip().startswith(b'{'):return json.loads(raw)
 require(raw.startswith(bytes([0,1,0,0,0,255,255,255,255])) and raw[-1]==11)
 # The published MIT save reader runs in an isolated context with no file system or network API.
 path=str(ROOT/'reader')
 if path not in sys.path:sys.path.insert(0,path)
 import quickjs
 ctx=quickjs.Context()
 ctx.set_memory_limit(128*1024*1024)
 ctx.set_max_stack_size(512*1024)
 ctx.set_time_limit(5)
 ctx.eval((ROOT/'reader/codec.js').read_text(encoding='utf8'))
 text=ctx.eval('(s=>SilkReader.decodeData(Uint8Array.from(s,c=>c.charCodeAt(0))))')(raw.decode('latin1'))
 return json.loads(text)
def summary(raw):
 doc=unpack(raw)
 require(isinstance(doc,dict))
 pd=doc['playerData'];sd=doc.get('sceneData') or {}
 require(isinstance(pd,dict) and isinstance(sd,dict) and number(pd.get('playTime')) and type(pd.get('silk')) in (float,int) and math.isfinite(pd['silk']))
 require(any(k in pd for k in ('scenesVisited','ToolEquips','Tools','respawnScene','hasNeedolin')))
 percent=pd.get('completionPercentage')
 require(percent is None or number(percent) and percent<=150)
 def rows(group,key,field):
  container=group.get(key)
  if container is None:return []
  require(isinstance(container,dict))
  records=container.get(field)
  if records is None:return []
  require(isinstance(records,list) and all(isinstance(r,dict)for r in records))
  return records
 def named(k):
  table={}
  for r in rows(pd,k,'savedData'):
   require(isinstance(r.get('Name'),str) and (r.get('Data') is None or isinstance(r['Data'],dict)))
   table.setdefault(r['Name'],r.get('Data') or {})
  return table
 tables={k:named(k) for k in ['Tools','ToolEquips','QuestCompletionData','Relics','MementosDeposited','ReelbugsDeposited','Collectables']}
 scenes={}
 for k,name in [('bool','persistentBools'),('int','persistentInts'),('geo','geoRocks')]:
  values={}
  for r in rows(sd,name,'serializedList'):
   require(isinstance(r.get('SceneName'),str) and isinstance(r.get('ID'),str) and type(r.get('Value')) in (int,bool))
   values.setdefault((r['SceneName'],r['ID']),r['Value'])
  scenes[k]=values
 journal={r['Name']:(r.get('Record') or {}).get('Kills',0)for r in rows(pd,'EnemyJournalKillData','list')if isinstance(r.get('Name'),str)}
 visited=pd.get('scenesVisited') or []
 require(isinstance(visited,list) and all(isinstance(v,str) for v in visited))
 visited=set(visited)
 steel=pd.get('SteelQuestSpots') or []
 if type(steel)==dict:steel=steel.get('savedData') or []
 def held(k):
  a=tables['Collectables'].get(k,{}).get('Amount')
  return number(a) and a>0
 def test(q):
  op,k=q[:2]
  if op=='any':return any(test(p)for p in q[1:])
  if op=='all':return all(test(p)for p in q[1:])
  if op=='seat':return pd.get('respawnScene')==k and pd.get('respawnMarkerName')==q[2]
  if op=='flag':return pd.get(k) is True
  if op=='min':return number(pd.get(k)) and pd[k]>=q[2]
  if op=='is':return type(pd.get(k))==type(q[2]) and pd[k]==q[2]
  if op=='visited':return k in visited
  if op=='journal':return k in journal
  if op=='kills':return number(journal.get(k)) and journal[k]>=q[2]
  if op=='held':return held(k)
  if op=='steel':return any(e.get('SceneName')==k and e.get('IsSeen') is True for e in steel if type(e)==dict)
  if op in ('memento','reel'):return held(k) or tables['ReelbugsDeposited' if op=='reel'else 'MementosDeposited'].get(k,{}).get('IsDeposited') is True
  if op in scenes:
   v=scenes[op].get((k,q[2]))
   if op=='bool':return v is True
   if type(v)!=int:return False
   if op=='geo':return v==0
   return v>=q[3] if q[4:]==['min'] else v==q[3]
  table,field={'quest':('QuestCompletionData','IsCompleted'),'relic':('Relics','IsCollected'),'tool':('Tools','IsUnlocked'),'crest':('ToolEquips','IsUnlocked')}[op]
  return tables[table].get(k,{}).get(field) is True
 room=pd.get('respawnScene')
 if not isinstance(room,str) or not re.fullmatch(r'[\w ()-]{1,80}',room):room=''
 return dict(anchor=ANCHORS.get(room+'|'+str(pd.get('respawnMarkerName'))),fingerprint=hashlib.sha256(raw).hexdigest()[:16],seconds=int(pd['playTime']),completion=percent,room=room,region=REGIONS.get(room.lower()),areas=sorted({REGIONS[k.lower()] for k in visited if k.lower() in REGIONS}),visits=len(visited),found=[k for k,v in RULES.items() if test(v)],synced=int(time.time()))
def local(p):
 return p.is_absolute() and not str(p).startswith('\\\\') and (os.name!='nt' or ct.windll.kernel32.GetDriveTypeW(p.anchor) in (2,3,6))
def clean(p):
 if not local(p):return False
 return not any(getattr(x.lstat(),'st_file_attributes',0)&1024 for x in (p,*p.parents) if x!=Path(p.anchor))
def installation():
 if os.name!='nt':return False
 import winreg
 roots=set()
 for hive,key,value in [(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam','SteamPath'),(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\WOW6432Node\Valve\Steam','InstallPath'),(winreg.HKEY_LOCAL_MACHINE,r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Steam App 1030300','InstallLocation')]:
  try:
   with winreg.OpenKey(hive,key)as reg:p=Path(winreg.QueryValueEx(reg,value)[0])
   if local(p):
    if (p/EXE).is_file():return True
    roots.add(p)
  except OSError:pass
 for drive in 'CDEFGHIJKLMNOPQRSTUVWXYZAB':
  top=Path(drive+':/')
  if local(top):roots.update([top/'SteamLibrary',top/'Steam',top/'Program Files (x86)'/'Steam'])
 for root in list(roots):
  try:
   v=(root/'steamapps/libraryfolders.vdf').read_text(encoding='utf8')
   roots.update(Path(k.replace('\\\\','\\'))for k in re.findall(r'"path"\s+"([^"]+)"',v))
  except (OSError,UnicodeError):pass
 for root in roots:
  if not local(root):continue
  apps=root/'steamapps'
  for name in ['Hollow Knight Silksong','Hollow Knight - Silksong','Silksong']:
   if (apps/'common'/name/EXE).is_file():return True
  try:
   match=re.search(r'"installdir"\s+"([^"/\\:]+)"',(apps/'appmanifest_1030300.acf').read_text(encoding='utf8'))
   if match and (apps/'common'/match[1]/EXE).is_file():return True
  except (OSError,UnicodeError):pass
 return False
def defaults():
 parent=Path.home()/'AppData/LocalLow/Team Cherry'
 return [parent/k for k in ['Hollow Knight Silksong','Silksong']]
def choose(title):
 if os.name!='nt':return
 class Browse(ct.Structure):
  _fields_=[('owner',ct.c_void_p),('root',ct.c_void_p),('display',ct.c_wchar_p),('title',ct.c_wchar_p),('flags',ct.c_uint),('callback',ct.c_void_p),('data',ct.c_void_p),('image',ct.c_int)]
 shell=ct.windll.shell32;ole=ct.windll.ole32
 ole.OleInitialize(None)
 try:
  b=Browse(title=title,flags=0x41);buf=ct.create_unicode_buffer(260)
  shell.SHBrowseForFolderW.restype=ct.c_void_p
  item=shell.SHBrowseForFolderW(ct.byref(b))
  if item:
   try:
    if shell.SHGetPathFromIDListW(ct.c_void_p(item),buf) and local(Path(buf.value)):return Path(buf.value)
   finally:ole.CoTaskMemFree(ct.c_void_p(item))
 finally:ole.OleUninitialize()
def slots(roots):
 result={}
 for root in roots:
  try:
   if not clean(root) or not root.is_dir():continue
   paths=[root]+[p for p in root.iterdir() if re.fullmatch('[0-9]{1,24}',p.name) and clean(p) and p.is_dir()]
   for folder in sorted(paths):
    for i in range(1,5):
     p=folder/f'user{i}.dat'
     if not p.is_file() or not clean(p) or p.stat().st_nlink!=1:continue
     token=hashlib.sha256(str(p).casefold().encode()).hexdigest()[:16]
     result[token]=(p,'Profile '+hashlib.sha256(str(folder).casefold().encode()).hexdigest()[:4].upper()+' · Slot '+str(i))
  except OSError:continue
 return result
def stamp(p):
 info=p.stat()
 require(0<info.st_size<=LIMIT and info.st_nlink==1 and clean(p) and SLOT.fullmatch(p.name))
 return info.st_mtime_ns,info.st_size,info.st_ino
def read_slot(p):
 before=stamp(p)
 def read():
  require(stamp(p)==before)
  if os.name=='nt':
   # Let the game read, write or replace its save while our short read is in progress.
   import msvcrt
   kernel=ct.WinDLL('kernel32',use_last_error=True);kernel.CreateFileW.restype=ct.c_void_p
   h=kernel.CreateFileW(str(p),0x80000000,7,None,3,0x00200000,None)
   if h==ct.c_void_p(-1).value:raise ct.WinError(ct.get_last_error())
   try:fd=msvcrt.open_osfhandle(h,os.O_RDONLY|os.O_BINARY)
   except Exception:kernel.CloseHandle(ct.c_void_p(h));raise
   with os.fdopen(fd,'rb')as f:raw=f.read(LIMIT+1)
  else:
   with p.open('rb')as f:raw=f.read(LIMIT+1)
  require(len(raw)==before[1] and stamp(p)==before)
  return raw
 first=read()
 time.sleep(.28)
 require(first==read())
 parsed=summary(first)
 require(stamp(p)==before)
 return parsed,before
class Link:
 def __init__(self,folder,write):
  self.path=folder/'connection.json';self.write=write
  self.lock=threading.RLock();self.seen=None;self.files={};self.installed=False;self.next=0;self.scan=0
  self.status='Disconnected';self.cfg={}
  try:
   state=json.loads(self.path.read_bytes())
   if state.get('consent') is True and state.get('format')==1:self.cfg=state
  except (OSError,ValueError,AttributeError):pass
  if self.cfg:self.status='Last snapshot' if self.cfg.get('snapshot') else 'Checking folders'
 def save(self):self.write(self.path,self.cfg)
 def refresh(self,force=False):
  with self.lock:
   now=time.monotonic()
   if now>=self.scan:
    self.installed=installation() or bool(self.cfg.get('game') and (Path(self.cfg['game'])/EXE).is_file())
    self.scan=now+90
   if not self.cfg or not force and now<self.next:return
   self.next=now+4
   roots=defaults()
   if self.cfg.get('folder'):roots.append(Path(self.cfg['folder']))
   self.files=slots(roots)
   token=self.cfg.get('selected')
   if token=='import':self.status='Imported snapshot';return
   if not token:self.status='Choose a slot' if self.files else 'No slots found';return
   if token not in self.files:self.status='Slot unavailable';self.seen=None;return
   if not force and not self.cfg.get('auto'):self.status='Auto sync off';return
   p=self.files[token][0]
   try:
    if not force and self.seen==stamp(p):return
    if not force and time.time()-p.stat().st_mtime<.7:self.status='Waiting for save';return
    data,version=read_slot(p)
    self.cfg['snapshot']=data
    self.save();self.seen=version;self.status='Synchronized'
   except Exception:
    self.seen=None;self.status='Save busy, incomplete or unsupported'
 def state(self):
  with self.lock:
   return dict(connected=bool(self.cfg),installed=self.installed,slots=[dict(id=k,label=v[1])for k,v in self.files.items()],selected=self.cfg.get('selected'),auto=self.cfg.get('auto',False),status=self.status,snapshot=self.cfg.get('snapshot'))
 def action(self,b):
  op=b.get('op')
  if op=='install' or op=='folder':
   require(self.cfg and len(b)==1)
   p=choose('Select the folder containing '+('user1.dat … user4.dat' if op=='folder' else EXE))
   if p is None:return self.state()
   require(clean(p) and p.is_dir())
   if op=='install':require((p/EXE).is_file())
   else:require(slots([p]) or p.name in ('Hollow Knight Silksong','Silksong'))
  with self.lock:
   if op=='connect' and b=={'op':'connect','consent':True} and b['consent'] is True:
    if not self.cfg:self.cfg=dict(format=1,consent=True,auto=True)
   else:
    require(bool(self.cfg))
    if op=='disconnect':
     self.cfg={};self.status='Disconnected';self.files={};self.seen=None;self.save();return self.state()
    elif op=='install':self.cfg['game']=str(p);self.scan=0
    elif op=='folder':self.cfg['folder']=str(p)
    elif op=='auto' and type(b.get('on'))==bool:
     self.cfg['auto']=b['on']
     if not b['on']:self.status='Auto sync off';self.save();return self.state()
    elif op=='select' and b.get('id') in self.files:
     if self.cfg.get('selected')!=b['id']:self.cfg.pop('snapshot',None)
     self.cfg['selected']=b['id'];self.seen=None
    elif op=='import' and type(b.get('file'))==str and len(b['file'])<=LIMIT*1.34:
     try:data=summary(base64.b64decode(b['file'],validate=True))
     except Exception:raise ValueError('Unsupported save')
     self.cfg.update(selected='import',snapshot=data);self.seen=None
    elif op=='refresh':self.scan=0
    else:raise ValueError('Invalid operation')
   self.save();self.refresh(True)
   return self.state()
