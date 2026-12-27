"""Run after surfaces.py with the same survey. All coordinates are local, never imported from comparison tiles."""
import sys,json,re,math,zlib,base64,csv
from pathlib import Path
from collections import Counter,defaultdict
import numpy as np
from shapely import Polygon,prepare,contains_xy

def read(p):return json.loads(Path(p).read_bytes())
def write(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
raw=read(sys.argv[1] if len(sys.argv)>1 else 'raw.json')
z=raw['survey']
g=read('data/regions.json')
frame={k.lower():v for k,v in raw['map']['map']['ROOMS'].items()}
rooms={r[5]:r for r in g['rooms']}
ms=[m for m in read('data/markers.json') if not m['id'].startswith('discover:')]
members={m['source']:m for m in ms}
sites=[v for v in read('reports/sites.json')['placements'] if not v['id'].startswith('discover:')]
import refine
refine.reset(ms,sites)
orig={v['id']:v for v in sites if v['site']==0}
focus=['Lore','Easter Egg','Miscellaneous']
for m in ms:
 for prop in ['also','confidence','evidence','reference','detail','revealRefs']:m.pop(prop,None)
 if m['cat'] in focus:
  pole=m['source'].startswith('misc:pole:')
  m.update(confidence=['Confirmed' if pole else 'Approximate']*len(m['pos']),reference=m['source'],
   evidence='Call pole measured in the scene survey.' if pole else 'Entrance or nearby landmark. The exact interaction point is unverified.')
def linearized(path):
 result=[]
 for ring in path.split('Z'):
  if not ring:continue
  points=[]
  for op,arguments in re.findall('([MLQ])([^MLQ]+)',ring):
   xy=list(map(float,arguments.replace(',',' ').split()))
   if op=='Q':
    a,b=points[-1];u,v,c,d=xy
    for k in range(1,13):
     t=k/12;r=1-t
     points.append((r*r*a+2*r*t*u+t*t*c,r*r*b+2*r*t*v+t*t*d))
   else:points.append(tuple(xy))
  poly=Polygon(points)
  prepare(poly)
  result.append((poly.bounds,poly))
 return result
surfaces=g["surfaces"]
checks=[(a['bounds'],linearized(a['shape']))for a in surfaces]
def inside(x,y):
 for (u,v,w,h),rings in checks:
  if u<=x<=u+w and v<=y<=v+h:
   if sum(bool(contains_xy(poly,x,y)) for (l,t,r,b),poly in rings if l<=x<=r and t<=y<=b)%2:return True
 return False

def interior(sc,near=None):
 x,y,w,h,packed=z['footprints'][sc]
 bits=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(packed)),np.uint8).reshape(h,-1),axis=1)[:,:w]
 j,i=np.nonzero(bits)
 pts=np.column_stack([i+x+.5,j+y+.5])
 center=pts.mean(axis=0) if near is None else np.array(near)
 for k in np.argsort(np.square(pts-center).sum(axis=1),kind='stable'):
  p=pts[k].tolist()
  if inside(*p):return p
 raise ValueError(sc)
def project(sc,u,v):
 x,y,w,h=frame[sc][:4]
 assert 0<=u<=1 and 0<=v<=1
 return [round(x+w*u,2),round(y+h*(1-v),2)]
def measured(sc,a,b):
 w,h=z['sizes'][sc]
 return project(sc,a/w,b/h)
def direct(ref):
 if ref=='!quill':
  i,=[i for i in raw['comparison'] if i['id'].endswith('Collectable Item Pickup - Quill Red')]
  sc=i['room'].lower()
  return [(sc,project(sc,i['u'],i['v']))]
 assert ref=='!cages'
 return [(sc,measured(sc,a,b)) for sc,_,obj,a,b in z['records']['NAME_SLAB_FLY_LARGE'] if obj.endswith(' Cage')]
def verify(m,pt):
 return not m.get('display') and math.dist(m['pos'][0],pt)<=2
def shared(src,cat,note,reason,ok=False):
 m=members[src]
 assert src in members  and cat!=m['cat']
 m.update(also=[cat],reference=src,detail=note,evidence=reason,confidence=['Confirmed' if ok and not m.get('display') else 'Approximate']*len(m['pos']))
# A treadmill is a Rosary Cache condition in the source. Preserve its ID.
t=members['extra:166']
assert 'Hero Treadmill Rosaries Paid' in str(raw['spots']['EXTRAS'][166])
shared('extra:166','Easter Egg','Run on the treadmill to the right of Loam until the gauge fills for a rosary.','Treadmill payout object and Loam’s room agree.',verify(t,measured('under_03d',*z['objects']['under_03d']['Hero Treadmill Rosaries Paid'])))
t['name']='Loam’s treadmill · Rosary Cache'
shared('extra:52',focus[2],'Rhinogrund encounter at the church.','The church spawn is recorded but the trigger is uncertain.')
shared('extra:886',focus[2],'Check the ring that operates the sliding gate.','The source identifies a sliding gate ring in this room.')
shared('poi:belltown_room_spare',focus[2],'Enter Bellhome to use the furnishings.','Bellhome entrance only.')
shared('bench:Ant_17:1581-1324',focus[2],'Spike trap. Disable it at the hidden lever to the left before resting.','The only Hunter’s March bench matches the trap lever scene and bench guide.',True)
shared('bench:Dust_10:1721-1032',focus[2],'Jammed bench. Clear the vines in a hidden room on the left after paying the toll.','The western bench matches the Sinner’s Road bench guide.',True)
shared('bench:Bay_Cave_11_bot:3304-1758',focus[2],'Look for the occupied eastern bench. Strike the body to clear the seat.','Eastern bench reference in Drowned Depths. Exact seat uncertain.')
for n in range(53,64):
 src='extra:'+str(n);m=members[src];sc=m['scene'].lower()
 xy,=[v for k,v in z['objects'][sc].items() if k.startswith(('Rhino','Rosary Pilgrim','Shell Fossil Mimic'))]
 agree=verify(m,measured(sc,*xy))
 shared(src,focus[2],'Look for this encounter in the indicated room.','Encounter and scene object agree within two map units.' if agree else 'Encounter room identified. The object and display positions differ.',agree)
for n in [94,95,96,97,99,101]:
 shared('task:'+str(n),focus[2],'Possible resting site for A Vassal Lost. The active sites depend on the run.','Steel Sentinel quest location. Only the area was independently corroborated.')
for n,desc in enumerate(['Shrine plaque','Lower-right fountain','Left fountain','Upper-right fountain'],858):
 shared('extra:'+str(n),focus[2],desc+' · Part of the three-fountain puzzle.','Plate identified by the puzzle record. Use it as a reference for the mechanism.')
for n in [1252,1202,1358,1326,1353,1415,1419,1421,1211,1314,1331,1401,1258,1279,
          1391,1392,1251,1310,1288,1286,1312,1311,1270,1343,1208,1268,1287,1303,1205,1344,1283,1276,1291,1255,1381,1411,1327,1394,1289,1265]:
 src='extra:'+str(n)
 assert members[src]['cat']=='Hidden Passage'
 shared(src,focus[2],'Secret room or passage. Check the surrounding walls.','Same room and passage type in the comparison map. Trigger position unverified.')
for n,v in enumerate(raw['spots']['EXTRAS']):
 if v[0]=='map' and v[-1] and isinstance(v[-1],dict) and v[-1].get('machine'):
  if 'extra:'+str(n) not in members or n==977:continue
  shared('extra:'+str(n),focus[2],'Map vending machine. Check the price before purchasing.','Source marks this map as sold by a machine. Exact switch position unverified.')
for line in Path('tools/discoveries.txt').read_text(encoding='utf8').splitlines():
 if not line or line.startswith('#'):continue
 if line.startswith('['):
  kind=line[1:-1];cat='Lore' if kind in ('Tablet','Needolin') else kind
  assert cat in focus
  continue
 slug,ref,label,desc=line.split('|')
 key='discover:'+kind.lower().replace(' ','-')+':'+slug
 name=('Needolin · ' if kind=='Needolin' else '')+label
 m=dict(id=key,source=key,original=label,name=name,cat=cat,sub=kind,pos=[],other=[],confidence=[],description=desc,requirements=[],score='',reference=ref)
 if ref.startswith('@'):
  a=members[ref[1:]];site=orig[a['id']]
  assert site['status'] not in ('Unverified','Unmapped Surface')
  ok=False
  if ref in ['@extra:1065','@tools:snare-setter','@tools:flintslate']:
   c,=[i for i in raw['comparison'] if i['room'].lower()==a['scene'].lower() and i['cat'] in ['tool','misc']]
   ok=verify(a,project(a['scene'].lower(),c['u'],c['v']))
  m.update(scene=a['scene'],region=a['region'],pos=[a['pos'][0]],accuracy='Workbench' if ok else 'Landmark',confidence=['Confirmed' if ok else 'Approximate'],
    evidence=('Workbench matches the pickup in both maps.' if ok else 'Reference point only · '+a['name']+'.'))
  if a.get('display',{}).get('0'):m['display']={'0':a['display']['0']}
  sites.append(dict(site,id=key,priorAlert=False))
 else:
  measuredSite=ref.startswith('!')
  targets=direct(ref) if measuredSite else [(ref,interior(ref))]
  for j,(sc,p) in enumerate(targets):
   area=rooms[sc][4]
   mode='Pickup' if ref=='!quill' else 'Cage encounter' if measuredSite else 'Room reference'
   if j==0:m.update(scene=sc,region=area,accuracy=mode)
   else:m['other'].append([area,mode,sc])
   m['pos'].append(p)
   q=interior(sc,p)
   usable=math.dist(q,p)<1.1 and inside(*p)
   method=None if usable else 'Nearest mapped interior of '+sc
   if method:m.setdefault('display',{})[str(j)]=dict(point=q,method=method)
   m['confidence'].append('Confirmed' if measuredSite and usable else 'Approximate')
   sites.append(dict(id=key,site=j,scene=sc,priorAlert=False,source=p,foundIn=[sc] if usable else [],display=p if usable else q,status='On measured surface' if usable else 'Room reference',reference=method))
  m['evidence']={'!quill':'Red quill pickup in the SilksongCompletionMap survey.','!cages':'Cage-bearing Wardenfly spawn in the scene survey. The enemy moves.'}.get(ref,'Room only. The dot is an interior reference, not a measured object.')
 ms.append(m)
refine.apply(ms,sites,rooms,inside,interior,shared)
assert len({m['id']for m in ms})==len(ms)
assert len(sites)==sum(len(m['pos']) for m in ms)
assert all(inside(*v['display']) for v in sites if v['id'].startswith('discover:'))
counts=Counter(m['cat'] for m in ms)
pos=defaultdict(list)
with Path('reports/discovery.csv').open('w',newline='',encoding='utf-8-sig') as out:
 cw=csv.writer(out);cw.writerow(['filter','entry','site','confidence','region','scene','x','y','display_x','display_y','basis','source_key','id','membership'])
 for m in ms:
  for j,p in enumerate(m['pos']):
   pos[str(p)].append(m['id'])
   if 'confidence' not in m:continue
   area,_,sc=m['other'][j-1] if j else [m['region'],None,m['scene']]
   if m['confidence'][j]=='Confirmed':assert str(j) not in m.get('display',{})
   cw.writerow([(m.get('also') or [m['cat']])[0],m['name'],j+1,m['confidence'][j],area,sc,*p,*m.get('display',{}).get(str(j),{}).get('point',p),m.get('siteEvidence',{}).get(str(j),m['evidence']),m['reference'],m['id'],'shared' if m.get('also') else 'added' if m['id'].startswith('discover:') else 'prior'])
import locator
locator.write(ms)
write('data/markers.json',ms)
write('reports/sites.json',dict(summary=Counter(i['status'] for i in sites),placements=sites))
write('reports/overlaps.json',{k:v for k,v in pos.items() if len(v)>1})
print(len(ms),len(sites),len(pos),Counter(i['status'] for i in sites))
for cat in focus:
 a=[m for m in ms if cat in [m['cat'],*m.get('also',[])]]
 print(cat,counts[cat],len(a),Counter(v for m in a for v in m['confidence']))

