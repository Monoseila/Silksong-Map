"""Fit the regional surfaces once, outside the application. Read reference
measurements only. Do not install the reference image or retain a pixel layer."""
from pathlib import Path
from collections import defaultdict,Counter
import json,sys,math,io,hashlib,urllib.request
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import find_contours
from shapely.geometry import LineString, Polygon
from shapely import contains_xy
from PIL import Image

def read(p):return json.loads(Path(p).read_bytes())
def write(p,data):Path(p).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
data=read(sys.argv[1] if len(sys.argv)>1 else 'raw.json')
m=data['map']['map'];g=read('data/regions.json');markers=read('data/markers.json')
rev=read('data/sources.json')['revision']
url=f'https://raw.githubusercontent.com/betorzdev/pharloom-calculator/{rev}/assets/map/pieces-hd.webp'
buf=urllib.request.urlopen(url,timeout=45).read()
ref=np.asarray(Image.open(io.BytesIO(buf)))
assert ref.shape==(m['SH']*2,m['SW']*2,4)
report=dict(reference=url,hash=hashlib.sha256(buf).hexdigest(),layouts=[])
del buf
special={'bone_east_weavehome':'Weavenest Cindril','shadow_weavehome':'Weavenest Murglin','crawl_05':'Weavenest Karn','abyss_08':'Weavenest Absolom','song_enclave_tube':'Songclave'}
foot=data['survey']['footprints']
def scene(sc):
 sc=sc.lower()
 while sc not in foot:
  if '_' not in sc:return None
  sc=sc.rsplit('_',1)[0]
 return sc
names={r[5]:special.get(r[5],r[4]) for r in g['rooms']}
g['zones'].update(special)
for r in g['rooms']:r[4]=names[r[5]]
# Per-scene statistics identify the principal interior and wall hues. Ignore
# sparse edge samples and keep regional differences even on shared map branches.
def mode(p):
 keys,counts=np.unique(p[:,0].astype(int)*65536+p[:,1].astype(int)*256+p[:,2],return_counts=True)
 return '#%06x'%keys[counts.argmax()]
def rgb(h):return tuple(bytes.fromhex(h[1:]))
def hexcolor(p):return '#%02x%02x%02x'%tuple(int(round(v)) for v in p)
def tone(p):
 # Read the two dominant ranges independently of the anti-aliased transition.
 a=p.max(axis=1);v=p[a<90];h=p[a>100]
 if len(v)<5 or len(h)<5:return None
 base=mode(v);edge=mode(h)
 return base,edge
samples=defaultdict(list)
for piece in m['PIECES']:
 if piece.get('dark'):continue
 sc=scene(piece['s'])
 assert sc in names,sc
 for row in piece['w']:
  for n in row:
   x,y,w,h,u,v=m['CELLS'][n]
   a=ref[2*v:2*(v+h),2*u:2*(u+w)]
   samples[sc].append((x,y,w,h,a))
assert samples.keys()==names.keys()
stats={};regions=defaultdict(list)
for sc,cells in samples.items():
 px=np.concatenate([a[a[:,:,3]>180,:3] for *_,a in cells])
 stats[sc]=tone(px);regions[names[sc]].append(px)
palette={k:tone(np.concatenate(v)) for k,v in regions.items()}
assert all(palette.values())
def stable(sc):
 area=palette[names[sc]]
 p=stats[sc] or area
 if math.dist(rgb(p[0]),rgb(area[0]))<5:return area
 return p
# Assemble numerical occupancy *before* tracing. Keep the room boundary
# sample set for checking markers, not as a collection of stroked rectangles.
masks={};metrics={}
for sc,cells in samples.items():
 x,y,w,h=foot[sc][:4]
 fill=np.zeros((2*h,2*w),np.uint8);wall=np.zeros_like(fill)
 base,edge=stable(sc)
 for u,v,b,c,a in cells:
  q=np.s_[2*(v-y):2*(v-y+c),2*(u-x):2*(u-x+b)]
  channel=a[:,:,3]
  fill[q]=np.maximum(fill[q],channel)
  # Measure boundaries instead of assuming every piece edge is a wall.
  light=a[:,:,:3].max(axis=2).astype(float)
  lo=max(rgb(base));hi=max(rgb(edge))
  slope=np.clip((light-lo)/max(1,hi-lo),0,1)
  wall[q]=np.maximum(wall[q],np.minimum(channel,255*slope).astype(np.uint8))
 masks[sc]=(x,y,fill,wall)
 metrics[sc]=dict(region=names[sc],samples=int(np.sum(fill>=128)),colors=[base,edge])
del cells,regions,samples,ref
report['scenes']=metrics
def fmt(x):return str(round(float(x),2)).removesuffix('.0')
def pt(p):return fmt(p[0])+','+fmt(p[1])
def ring(coords):
 # Detect hard turns before creating tangents. Keep any right angle with
 # straight incident edges. Round only sustained bends, scaled to local length.
 n=len(coords);prev=np.roll(coords,1,0);nxt=np.roll(coords,-1,0)
 u=coords-prev;v=nxt-coords
 A=np.linalg.norm(u,axis=1);B=np.linalg.norm(v,axis=1)
 cos=(u*v).sum(axis=1)/np.maximum(.0001,A*B)
 bend=(cos>.38)&(cos<.99999)
 # Near-orthogonal junctions at long axis-aligned runs are intentional.
 dist=np.minimum(np.minimum(A,B)*.48,.66/np.maximum(.4,np.sqrt(1-cos.clip(-1,1))))
 t=np.where(bend,dist,0)[:,None]
 start=coords-t*u/np.maximum(.001,A[:,None]);end=coords+t*v/np.maximum(.001,B[:,None])
 out=['M'+pt(end[-1])]
 for i,p in enumerate(coords):
  if bend[i]:out.append('L'+pt(start[i])+'Q'+pt(p)+' '+pt(end[i]))
  else:out.append('L'+pt(p))
 return ''.join(out)+'Z'
def outline(samples,x,y,wall=False):
 # Half-unit observations plus a sub-sample fit. Reject isolated specks.
 m=np.pad(samples,3)
 raw=m>127
 cc,n=ndi.label(raw,np.ones((3,3)))
 tiny=np.bincount(cc.ravel())< (7 if wall else 4)
 m[tiny[cc]]=0
 field=ndi.gaussian_filter(m.astype(np.float32),.68)
 curves=[]
 for loop in find_contours(field,127.5):
  p=(loop[:,::-1]-2.5)*.5
  path=LineString(p).simplify(.245,preserve_topology=True)
  co=np.asarray(path.coords)[:-1]
  if len(co)<3 or Polygon(co).area<.30:continue
  curves.append(ring(co+np.array([x,y])))
 return ''.join(curves)
def anchors(core,x,y):
 # Widest spaces near the area center first, followed by alternate clearances.
 dist=ndi.distance_transform_edt(np.pad(core,1))[1:-1,1:-1]
 Y,X=ndi.center_of_mass(core)
 candidates=[]
 for _ in range(18):
  j,i=divmod(dist.argmax(),dist.shape[1]);r=dist[j,i]
  if r<3:break
  candidates.append([x+(i+.5)/2,y+(j+.5)/2,round(r*.5,2)])
  d=max(16,int(r*.8))
  dist[max(0,j-d):j+d,max(0,i-d):i+d]=0
 candidates.sort(key=lambda a:math.hypot(a[0]-x-X/2,a[1]-y-Y/2)-a[2]*4)
 return candidates
def group(layers):
 x=min(v[0]for v in layers);y=min(v[1]for v in layers)
 w=max((u-x)*2+f.shape[1] for u,v,f,a in layers)
 h=max((v-y)*2+f.shape[0] for u,v,f,a in layers)
 fill=np.zeros((h,w),np.uint8);wall=np.zeros_like(fill)
 for u,v,f,a in layers:
  i,j=(u-x)*2,(v-y)*2
  sl=np.s_[j:j+f.shape[0],i:i+f.shape[1]]
  fill[sl]=np.maximum(fill[sl],f)
  wall[sl]=np.maximum(wall[sl],a)
 return x,y,fill,wall
# One geometric surface per area and Act. Only store differing variants twice.
cache={};surfaces=[];layouts=[]
for late in (0,1):
 layers=defaultdict(list)
 for sc in names:
  if g['era'].get(sc,late)==late:layers[names[sc]].append(sc)
 ids=[]
 for name,ls in layers.items():
  sig=tuple(ls)
  if sig not in cache:
   x,y,f,w=group([masks[sc]for sc in ls])
   shape=outline(f,x,y)
   base,edge=palette[name]
   # Display a single uninterrupted fill. The second path set contains only
   # surveyed walls, with no automatic outline along cuts between pieces.
   borders=[];sections=[]
   for a,b in sorted(set(stable(sc)for sc in ls)):
    u,v,part,lines=group([masks[sc] for sc in ls if stable(sc)==(a,b)])
    if a!=base:sections.append([a,outline(part,u,v)])
    borders.append([b,outline(lines,u,v,True)])
   opts=anchors((f>=128)&(w<128),x,y)
   assert opts and shape,name
   if name=='Bone Bottom':opts.sort(key=lambda a:math.hypot(a[0]-583,a[1]-1438)-2*a[2])
   cache[sig]=len(surfaces)
   surfaces.append(dict(name=name,bounds=[x,y,f.shape[1]/2,f.shape[0]/2],fill=base,edge=edge,shape=shape,sections=sections,borders=borders,anchors=opts))
  ids.append(cache[sig])
 layouts.append(ids)
 report['layouts'].append(dict(areas=len(ids),scenes=sum(map(len,layers.values())),quadratic=sum(surfaces[j]['shape'].count('Q') for j in ids)))
g.update(layouts=layouts,surfaces=surfaces)
g['labels']=[[surfaces[j]['name'],*surfaces[j]['anchors'][0][:2]]for j in layouts[0]]
report.update(palette=palette)
print(report['layouts'])
write('reports/surfaces.json',report)
write('data/regions.json',g)
# Keep the source tuple immutable. Use a separate cartographic reference for
# objects in recesses, and disclose the distance in the popup and audit.
from scipy.ndimage import distance_transform_edt
from functools import lru_cache
@lru_cache(None)
def interior(sc):
 x,y,f,b=masks[sc]
 clear=(f>180)&(b<125)
 if not clear.any():clear=f>180
 depth=distance_transform_edt(np.pad(clear,1))[1:-1,1:-1]
 j,i=np.where(depth>=min(3,depth.max()))
 return cKDTree(np.c_[x+(i+.5)/2,y+(j+.5)/2])
def covers(sc,p):
 x,y,f,b=masks[sc]
 i,j=math.floor(2*(p[0]-x)),math.floor(2*(p[1]-y))
 return 0<=j<len(f) and 0<=i<f.shape[1] and f[j,i]>=128
# A source sample exactly on a pixel edge can fall on the other side of
# the fitted contour. Check the actual Béziers as well, with even-odd winding.
import re
from shapely import prepare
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
checks=[(a['bounds'],linearized(a['shape']))for a in surfaces]
def inside(x,y):
 for (u,v,w,h),rings in checks:
  if u<=x<=u+w and v<=y<=v+h:
   if sum(bool(contains_xy(poly,x,y)) for (l,t,r,b),poly in rings if l<=x<=r and t<=y<=b)%2:return True
 return False
journal={j['id']:data['journal-rooms']['journalRooms'].get(j['key'],[])for j in data['journal']['BOOK']}
index={i['id']:i for i in markers}
review=read('reports/marker_audit.json')
flagged={a['id']for a in review['offsetReview']}
audit=[];changes=Counter()
for item in markers:
 item.pop('display',None);item.pop('outside',None)
 refs={}
 for n,p in enumerate(item['pos']):
  raw=(item['other'][n-1][2] if n else item['scene']).lower()
  area=item['other'][n-1][0] if n else item['region']
  sc=scene(raw)
  if not raw and item['id'].startswith('journal:'):
   habitats=journal.get(item['id'][8:],[])
   if habitats:
    raw=habitats[0][0].lower()
    sc=scene(raw)
  if sc in special and n==0 and item['cat']!='Needolin Door':item['region']=area=special[sc]
  found=[k for k in masks if covers(k,p)]
  method=None;anchor=None
  if found and not inside(*p):
   target=min(found,key=lambda k:interior(k).query(p)[0])
   tree=interior(target)
   anchor=tree.data[tree.query(p)[1]].tolist()
   method='Boundary reference in '+target
   status='Boundary reference'
  elif found:
   status='On measured surface'
  elif raw in ('ant_08','halfway_01'):
   anchor=min(index['poi:halfway_01']['pos'],key=lambda a:math.dist(p,a))
   method='Halfway Home entrance';status='Entrance'
  elif area=='Surface':
   status='Unmapped Surface'
  elif sc in masks and raw not in ('memory_ant_queen','memory_coral_tower','shellwood_11b_memory'):
   target=sc
   if not n and item['accuracy'] in ('Interior entrance','Memory access') or raw!=target and raw in data['survey']['doors']:
    src=[v[0]for v in data['survey']['doors'].get(raw,[]) if v[0] in masks]
    if src:target=min(src,key=lambda a:interior(a).query(p)[0])
   tree=interior(target)
   dist,j=tree.query(p)
   if not (item['id'] in flagged) and dist>25 and names.get(sc)==area:
    alt=[k for k in masks if names[k]==area]
    nearest=min(alt,key=lambda k:interior(k).query(p)[0])
    if interior(nearest).query(p)[0]+8<dist:
     target=nearest;tree=interior(target);dist,j=tree.query(p)
   if dist<=52:
    anchor=tree.data[j].tolist()
    method=('Nearby region reference in ' if target!=sc else 'Nearest mapped interior of ')+target
    status='Room reference'
   else:status='Unverified'
  else:
   src=[v[0]for v in data['survey']['doors'].get(raw,[]) if v[0] in masks]
   if src and (best:=min(src,key=lambda a:interior(a).query(p)[0])):
    tree=interior(best);dist,j=tree.query(p)
    if dist<9:
     anchor=tree.data[j].tolist()
     method='Mapped approach in '+best
     status='Approach'
    else:status='Unverified'
   else:status='Unverified'
  if anchor:
   if not any(covers(k,anchor) for k in masks):
    assert status=='Entrance'
    target='greymoor_03'
    tree=interior(target);gap,j=tree.query(anchor);assert gap<8
    anchor=tree.data[j].tolist()
   refs[n]=dict(point=anchor,method=method)
  if status in ('Unverified','Unmapped Surface') and not n:item['outside']=True
  changes[status]+=1
  audit.append(dict(id=item['id'],site=n,scene=raw,priorAlert=not n and item['id'] in flagged,source=p,foundIn=found,display=anchor or p,status=status,reference=method))
 if refs:item['display']=refs
assert sum(r['priorAlert']for r in audit)==89
print(changes,Counter(r['status']for r in audit if r['priorAlert']))
write('data/markers.json',markers)
write('reports/sites.json',dict(summary=changes,placements=audit))


