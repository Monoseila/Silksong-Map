"""Private loopback service. Run with Python 3.10 or later."""
import argparse, ctypes as ct, json, os, sys, re, threading, time, uuid, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.request import urlopen
from ctypes import wintypes as wt

ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
import game
GAME='Hollow Knight Silksong.exe'
class Process(ct.Structure):
    _fields_=[('size',wt.DWORD),('usage',wt.DWORD),('pid',wt.DWORD),('heap',ct.c_size_t),('module',wt.DWORD),('threads',wt.DWORD),('parent',wt.DWORD),('priority',wt.LONG),('flags',wt.DWORD),('name',wt.WCHAR*260)]
def detect():
    k=ct.WinDLL('kernel32',use_last_error=True)
    snap=k.CreateToolhelp32Snapshot
    snap.restype=wt.HANDLE
    handle=snap(2,0)
    if handle in (None,ct.c_void_p(-1).value):raise OSError('Snapshot failed')
    found=set()
    try:
        rec=Process();rec.size=ct.sizeof(rec)
        read=k.Process32FirstW
        while read(wt.HANDLE(handle),ct.byref(rec)):
            if rec.name.casefold()==GAME.casefold():found.add(rec.pid)
            read=k.Process32NextW
        if ct.get_last_error()!=18:raise OSError('Process enumeration incomplete')
    finally:k.CloseHandle(wt.HANDLE(handle))
    return found

def awake():
    t=ct.c_ulonglong()
    if not ct.windll.kernel32.QueryUnbiasedInterruptTime(ct.byref(t)):raise OSError('Clock unavailable')
    return t.value/10000000

def check(ok):
    if not ok:raise ValueError('Invalid or incompatible backup')
def number(v):return type(v) in (float,int) and abs(v)<1e12
def validpoint(p):return type(p)==list and len(p)==2 and all(number(v) and 0<=v<=lim for v,lim in zip(p,[3795,2237]))
def strings(v):return type(v)==list and all(type(i)==str for i in v)
def default():
    return dict(late=False,found={},notes={},mode='all',hidden={'all':[],'required':[]},version='current',view={'x':705,'y':1450,'z':1.87},fold=[],closed=False,custom=[],cats=[],undo=[],redo=[])
BASE=set(sum(json.loads((ROOT/'data/categories.json').read_text()).values(),[]))
def validate(s):
    check(type(s)==dict)
    s.setdefault('late',False)
    check(set(s)==set(default()) and type(s['late'])==bool)
    check(s['mode'] in ('all','required') and s['version'] in ('current','legacy') and type(s['closed'])==bool)
    check(isinstance(s['found'],dict) and all(v is True for v in s['found'].values()))
    check(isinstance(s['notes'],dict) and all(isinstance(v,str) for v in s['notes'].values()))
    check(strings(s['fold']) and all(strings(s['hidden'][v]) for v in ('all','required')))
    v=s['view'];check(validpoint([v['x'],v['y']]) and number(v['z']) and .001<=v['z']<=17)
    check(all(type(s[k])==list for k in ['custom','cats','undo','redo']))
    ids=set();cats=set()
    for a in s['cats']+s['custom']:
        check(isinstance(a['name'],str) and 0<len(a['name'].strip())<=100 and re.fullmatch('#[0-9a-fA-F]{6}',a['color']) and isinstance(a['icon'],str))
    for a in s['cats']:
        check(a['name'] not in BASE|cats and a['name'] not in ['__proto__','constructor','prototype'])
        cats.add(a['name'])
    for a in s['custom']:
        check(a['custom'] is True and re.fullmatch('user:[a-f0-9-]+',a['id']) and a['cat'] in cats and a['id'] not in ids)
        check(len(a['pos'])==1 and validpoint(a['pos'][0]) and not a.get('score'))
        check(a['requirements']==[] and a['other']==[] and all(isinstance(a[k],str) for k in ('description','region','accuracy')))
        ids.add(a['id'])
    for a in s['undo']+s['redo']:check(strings(a['ids']) and type(a['on'])==bool)
    return s

def encode(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
def timer_data(t):
    check(number(t['seconds']) and t['seconds']>=0 and type(t['paused'])==bool)
    return dict(seconds=t['seconds'],paused=t['paused'])
ALIASES=json.loads((ROOT/'data/completion.json').read_bytes())['aliases']
def merge_vendors(state):
    # An old check on either alias is sufficient. Collapse the two action
    # histories using the OR of their states, preserving unrelated actions.
    legacy=set(state['found'])|set(state['notes'])
    for a in state['undo']+state['redo']:legacy.update(a['ids'])
    for old,new in ALIASES.items():
        if old not in legacy:continue
        flags=state['found']
        for stack in ['undo','redo']:
            values={k:bool(flags.get(k)) for k in (old,new)}
            actions=[]
            for a in reversed(state[stack]):
                if old not in a['ids'] and new not in a['ids']:
                    actions.append(a)
                    continue
                before=any(values.values())
                for k in values:
                    if k in a['ids']:values[k]=a['on'] if stack=='redo' else not a['on']
                ids=[i for i in a['ids'] if i not in values]
                if before!=any(values.values()):ids.append(new)
                if ids:actions.append(dict(ids=ids,on=a['on']))
            state[stack]=actions[::-1]
        if flags.pop(old,False):flags[new]=True
        notes=state['notes']
        text=notes.pop(old,'')
        if text and text!=notes.get(new):notes[new]='\n\n'.join(filter(None,[notes.get(new),text]))
def migrate(doc):
    check(type(doc)==dict and doc.get('schema') in (1,2))
    if doc['schema']==1:doc['state']={**default(),**doc['state']}
    check(doc.get('dataset',1)==1)
    validate(doc['state']);timer_data(doc['timer'])
    merge_vendors(doc['state'])
    return doc

def atomic(path,data):
    temp=path.with_suffix('.tmp')
    with open(temp,'wb') as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(temp,path)

class Store:
    def __init__(self,root):
        self.folder=root/'saves';self.back=root/'backups'
        for folder in [self.folder,self.back]:folder.mkdir(exist_ok=True,parents=True)
        self.lock=threading.RLock();self.warning='';self.last_backup=-100
        self.state=default();self.rev=0;self.t=dict(seconds=0,paused=False)
        self.running=False;self.error=False;self.last=None;self.prev=set()
        self.pending=self.folder/'restore.json'
        self.progress=self.folder/'progress.json';self.clock=self.folder/'timer.json'
        if self.pending.is_file():
            doc=migrate(json.loads(self.pending.read_bytes()))
            atomic(self.progress,encode(doc))
            atomic(self.clock,encode(dict(schema=2,dataset=1,timer=doc['timer'])))
            self.pending.unlink()
        self.load()
        self.link=game.Link(self.folder,lambda p,v:atomic(p,encode(v)))
    def watch(self,stop):
        while not stop.is_set():
            try:self.link.refresh()
            except Exception:self.link.status='Connection unavailable'
            stop.wait(2)
    def load(self):
        for path in (self.progress,self.clock):
            if not path.exists() and not path.with_suffix('.tmp').exists() and not path.with_suffix('.prev').exists():continue
            for p in [path,path.with_suffix('.tmp'),path.with_suffix('.prev'),*self.backups()]:
                if not p.is_file():continue
                try:
                    v=json.loads(p.read_bytes())
                    check(v['schema'] in [1,2] and v.get('dataset',1)==1)
                    if path==self.progress:
                        state=validate({**default(),**v['state']} if v['schema']==1 else v['state'])
                        merge_vendors(state)
                        check(type(v['rev'])==int)
                        self.rev=v['rev'];self.state=state
                    else:self.t=timer_data(v['timer'])
                except (ValueError,UnicodeError,TypeError,KeyError,IndexError,AttributeError):continue
                if p!=path:
                    if path.exists():os.replace(path,self.folder/(path.name+'.damaged-'+uuid.uuid4().hex))
                    atomic(path,p.read_bytes())
                    self.warning='Recovered from a previous save. Check your progress and backups.'
                break
            else:raise RuntimeError('No valid '+path.name+' generation. Original files preserved.')
    def write(self,p,obj):
        if p.is_file():atomic(p.with_suffix('.prev'),p.read_bytes())
        atomic(p,encode({'schema':2,'dataset':1,**obj}))
    def backups(self):return sorted(self.back.glob('run-*.json'),reverse=True)
    def snapshot(self):
        return dict(schema=2,dataset=1,rev=self.rev,state=self.state,timer=self.t.copy())
    def backup(self):
        atomic(self.back/('run-'+str(time.time_ns())+'.json'),encode(self.snapshot()))
        for p in self.backups()[60:]:p.unlink()
        self.last_backup=time.monotonic()
    def save(self,s,rev,force=False):
        if self.pending.exists() and not force:raise ValueError('Restore pending. Restart the server.')
        if rev!=self.rev:raise ValueError('Progress changed in another tab. Reload before editing.')
        validate(s)
        if time.monotonic()-self.last_backup>=60:self.backup()
        self.write(self.progress,dict(state=s,rev=rev+1))
        self.state=s;self.rev+=1
        return dict(rev=self.rev)
    def tick(self,pids,now):
        self.error=pids is None
        running=bool(pids) and not self.t['paused']
        if running and self.last is not None and self.prev.intersection(pids) and 0<now-self.last<=2.75:
            self.t['seconds']+=now-self.last
            self.write(self.clock,dict(timer=self.t))
        self.last=now if running else None;self.prev=pids or set();self.running=running
    def adjust(self,t):
        val=timer_data(t)
        self.write(self.clock,dict(timer=val));self.t=val;self.last=None;self.running=False
    def monitor(self,stop):
        while not stop.is_set():
            try:
                with self.lock:
                    try:pids,now=detect(),awake()
                    except (OSError,AttributeError):pids,now=None,0
                    self.tick(pids,now)
            except OSError:
                self.error=True;self.running=False;self.last=None
            stop.wait(1)
    def route(self,path,b):
        if path=="/game" and type(b)==dict:return self.link.action(b)
        if path=="/game" and b is None:return self.link.state()
        with self.lock:
            if path=='/state' and b is None:return dict(state=self.state,rev=self.rev,warning=self.warning)
            if path=='/time' and b is None:return dict(**self.t,running=self.running,detected=bool(self.prev),error=self.error)
            if path=='/export' and b is None:return self.snapshot()
            if path=='/backups' and b is None:return [p.name for p in self.backups()]
            if path=='/ping' and b is None:return {'app':'Pharloom','root':uuid.uuid5(uuid.NAMESPACE_URL,str(ROOT)).hex}
            check(type(b)==dict)
            if path=='/save':return self.save(b['state'],b['rev'])
            if path=='/timer':
                val=self.t.copy()
                if 'seconds' in b:val['seconds']=b['seconds']
                if 'paused' in b:val['paused']=b['paused']
                timer_data(val);self.backup();self.adjust(val);return self.t
            if path=='/backup':self.backup();return {}
            if path in ('/restore','/import'):
                if path=='/restore':
                    file=next((p for p in self.backups() if p.name==b['name']),None);check(file)
                    doc=json.loads(file.read_bytes())
                else:doc=b['doc']
                migrate(doc)
                if b['rev']!=self.rev:raise ValueError('Progress changed in another tab. Reload before restoring.')
                pending=dict(schema=2,dataset=1,rev=self.rev+1,state=doc['state'],timer=doc['timer'])
                self.backup()
                atomic(self.pending,encode(pending))
                result=self.save(doc['state'],b['rev'],True);self.adjust(doc['timer'])
                self.pending.unlink()
                return result
            raise ValueError('Unknown operation')

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def send(self,data,mime='application/json',status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; object-src 'none'; base-uri 'none'")
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        try:self.end_headers();self.wfile.write(data)
        except ConnectionError:pass
    def handle_route(self,post=False):
        host='127.0.0.1:'+str(self.server.server_port)
        if self.headers.get('Host')!=host or self.headers.get('Origin','http://'+host)!='http://'+host:
            return self.send(b'Local requests only','text/plain',403)
        path=self.path
        if path=='/game' and (self.headers.get('X-Atlas')!='local' or self.headers.get('Sec-Fetch-Site','same-origin')!='same-origin' or (post and self.headers.get('Origin')!='http://'+host)):
            return self.send(b'Local app only','text/plain',403)
        if not post:
            if path=='/':path='/index.html'
            if path=='/data/spacing.bin':
                try:data=(ROOT/'data/spacing.bin').read_bytes()
                except OSError:data=b''
                return self.send(data,'application/octet-stream')
            if re.fullmatch(r'/(index\.html|style\.css|app\.js|icons\.js|atlas\.js|spacing\.js|sigil\.svg|cinzel\.woff2|data/(markers|categories|completion|regions|sources)\.json)',path):
                p=(ROOT if path.startswith('/data/') else ROOT/'frontend')/path[1:]
                return self.send(p.read_bytes(),{'.js':'text/javascript','.css':'text/css','.json':'application/json','.html':'text/html; charset=utf-8','.svg':'image/svg+xml','.woff2':'font/woff2'}[p.suffix])
        try:
            b=None
            if post:
                length=int(self.headers['Content-Length'])
                if path=='/game':check(length<9*1024*1024)
                check(0<length<=32*1024*1024 and self.headers.get_content_type()=='application/json')
                b=json.loads(self.rfile.read(length));check(type(b)==dict)
            result=self.server.store.route(path,b)
            self.send(encode(result))
        except (ValueError,KeyError,IndexError,TypeError,AttributeError,RecursionError) as e:
            self.send((str(e) if str(e).startswith('Progress changed') else 'Invalid request or incompatible file').encode(),'text/plain',400)
        except OSError:self.send(b'Unable to save. Check disk space and permissions.','text/plain',500)
    def do_GET(self):self.handle_route()
    def do_POST(self):self.handle_route(True)

class LocalServer(ThreadingHTTPServer):
    request_queue_size=32
    allow_reuse_address=False
    def server_bind(self):
        if os.name=='nt':
            import socket
            self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        super().server_bind()
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--browser',action='store_true')
    parser.add_argument('--port',type=int,default=18742)
    parser.add_argument('--profile',type=Path,default=ROOT)
    args=parser.parse_args();url='http://127.0.0.1:'+str(args.port)
    # Prefer a running copy, including when an earlier port is occupied.
    try:server=LocalServer(('127.0.0.1',args.port),Handler)
    except OSError:
        try:
            from urllib.request import build_opener,ProxyHandler,HTTPRedirectHandler
            class NoRedirect(HTTPRedirectHandler):
                def redirect_request(self,*args):return None
            with build_opener(ProxyHandler({}),NoRedirect()).open(url+'/ping',timeout=1) as response:
                check(json.loads(response.read(512)).get('root')==uuid.uuid5(uuid.NAMESPACE_URL,str(ROOT)).hex)
        except Exception:
            print('Port '+str(args.port)+' is occupied. Close the other service or use --port with a free port.')
            return 1
        if args.browser:webbrowser.open(url)
        print('Pharloom is already running.');return
    server.store=Store(args.profile)
    stop=threading.Event()
    worker=threading.Thread(target=server.store.monitor,args=(stop,),daemon=True);worker.start()
    watcher=threading.Thread(target=server.store.watch,args=(stop,),daemon=True);watcher.start()
    print('Pharloom is running at '+url+'\nKeep this window open for the map and optional read-only sync. Press Ctrl+C to stop.',flush=True)
    if args.browser:threading.Timer(.35,webbrowser.open,args=(url,)).start()
    try:server.serve_forever(poll_interval=.5)
    except KeyboardInterrupt:pass
    finally:stop.set();worker.join(3);watcher.join(3);server.server_close()
if __name__=='__main__':sys.exit(main())
