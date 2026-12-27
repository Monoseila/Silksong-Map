"""Build original vector cartography from scene occupancy and transition measurements.
No atlas images or executable source modules are loaded."""
import base64, zlib, json, math, statistics
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
from scipy import ndimage as ndi
from skimage.measure import find_contours
from shapely import LineString, contains_xy, Polygon

def write(path,data):
 Path(path).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

def contours(raw):
 # Decode numerical in-room occupancy, then fit a metric boundary between samples.
 # Filter at less than a map unit. Test topology on the original sample grid.
 x,y,w,h,values=raw
 a=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(values)),np.uint8).reshape(h,-1),axis=1)[:,:w].astype(bool)
 assert a.sum()
 pad=3
 f=np.pad(a,pad)
 signed=ndi.distance_transform_edt(f)-ndi.distance_transform_edt(~f)
 yy,xx=np.mgrid[:h,:w]
 def topology(v):return ndi.label(v)[1],ndi.label(~np.pad(v,1))[1]
 reference=topology(a)
 for sigma,tol in [(.68,.38),(.57,.26),(.45,.15),(0,.08)]:
  field=ndi.gaussian_filter(signed,sigma) if sigma else signed
  rings=[];reconstructed=np.zeros_like(a)
  for loop in find_contours(field,0):
   path=LineString(loop[:,::-1]).simplify(tol,preserve_topology=True)
   coords=np.asarray(path.coords)-pad
   if len(coords)<4:continue
   coords=np.round(coords,2)
   reconstructed^=contains_xy(Polygon(coords),xx,yy)
   rings.append(coords+np.array([x+.5,y+.5]))
  overlap=float((a&reconstructed).sum())/float((a|reconstructed).sum())
  if overlap==1.0 and topology(reconstructed)==reference:break
 assert overlap==1.0 and topology(reconstructed)==reference
 def fmt(v):return str(round(float(v),2)).removesuffix('.0')
 svg=''.join('M'+' '.join(fmt(u)+','+fmt(v) for u,v in r[:-1])+'Z' for r in rings)
 return svg,overlap,int(a.sum()),len(rings),sum(len(r)-1 for r in rings),a

class Survey:
 def __init__(self,d,names):
  self.rooms={k.lower():r for k,r in d['map']['map']['ROOMS'].items()}
  self.names=names
  self.era={}
  for sc in self.rooms:
   if 'destroyed' in sc and not sc.startswith('cradle_destroyed_challenge'):self.era[sc]=1
  for piece in d['map']['map']['PIECES']:
   sc=piece['s'].lower()
   if piece.get('hide')==['flag','act3MapUpdated']:self.era[sc]=0
   if piece.get('dark'):self.era[sc]=-1
  self.source=d['survey'];self.sizes=self.source['sizes']
  self.drawn=self.source['footprints']
  self.graph={k.lower():set(j.lower() for j in v) for k,v in d['graph']['graph'].items()}
  self.entry=self.source['doors']
  self.access=defaultdict(list)
  self.placed=[];self.unplaced=[];self.maps={};self.rooms_out=[]
  for dst,ls in self.entry.items():
   for src,gate,x,y in ls:
    pt=self.project(src,x,y)
    if not pt:
     self.unplaced.append([src,dst,gate])
     continue
    v=[src,dst,gate,*pt]
    if v not in self.placed:self.placed.append(v)
    if pt not in [q[1] for q in self.access[dst]]:self.access[dst].append([src,pt,gate])
 def project(self,sc,x,y):
  if sc not in self.drawn or sc not in self.sizes:return None
  r=self.rooms[sc]
  w,h=self.sizes[sc]
  if sc=='under_13':
   # The parent has zero area. Only use the common envelope of matching parts.
   r=self.rooms['under_13_bot']
  if not min(w,h,r[2],r[3]) or not (-1<=x<=w+1 and -1<=y<=h+1):return None
  px=r[0]+x*r[2]/w;py=r[1]+(1-y/h)*r[3]
  if sc=='abyss_09' and y>h-1:py=self.rooms['abyss_09_top'][1]
  if not(0<=px<=3795 and 0<=py<=2237):return None
  return [round(px,2),round(py,2)]
 def area(self,sc):
  if sc=='song_enclave':return 'Songclave'
  if sc.startswith('mosstown_'):return 'Mosshome'
  if sc=='bonegrave':return 'Bonegrave'
  if sc=='organ_01':return 'Exhaust Organ'
  if sc.startswith('coral_tower'):return 'Coral Tower'
  return self.names[self.rooms[sc][4]]
 def separation(self,sc,point):
  (x,y,_,_),mask=self.maps[sc]
  rows,cols=np.nonzero(mask)
  return float(np.hypot(cols+x+.5-point[0],rows+y+.5-point[1]).min())
 def build(self):
  labels=defaultdict(list);metrics={};sceneinfo={}
  for sc,rec in self.drawn.items():
   svg,overlap,pixels,n,verts,mask=contours(rec);bounds=rec[:4]
   self.maps[sc]=(bounds,mask)
   if self.era.get(sc)==-1:continue
   area=self.area(sc)
   self.rooms_out.append([*bounds,area,sc,svg])
   labels[area].append((bounds,pixels))
   sceneinfo[sc]=dict(region=area,bounds=bounds,samples=pixels,rings=n,vertices=verts,agreement=round(overlap,6))
  centroids=[]
  for area,items in labels.items():
   mass=sum(p for box,p in items)
   centre=[round(sum((b[i]+b[i+2]*.5)*p for b,p in items)/mass,1) for i in (0,1)]
   if area=='Bone Bottom':
    b=self.rooms['bonetown']
    centre=[round(b[i]+b[i+2]/2,1) for i in (0,1)]
   centroids.append([area,*centre])
  # Endpoints are independent. Pair only mutually closest opposing transitions.
  # Do not connect points inferred from neighboring room envelopes.
  raw=[];outside=[]
  for row in self.placed:
   delta=self.separation(row[0],row[3:])
   if delta>8:outside.append(dict(source=row[0],destination=row[1],gate=row[2],projected=row[3:],distance=round(delta,2)))
   else:raw.append(row)
  for dst,sites in self.access.items():
   self.access[dst]=[v for v in sites if self.separation(v[0],v[1])<=8]
  ix=defaultdict(list)
  for i,(src,dst,*_) in enumerate(raw):ix[src,dst].append(i)
  reverse={}
  for i,(src,dst,gate,x,y) in enumerate(raw):
   options=ix.get((dst,src),[])
   if not options or dst not in self.graph.get(src,set()):continue
   ds=sorted((math.dist([x,y],raw[j][3:]),j) for j in options)
   if ds[0][0]<=12 and (len(ds)==1 or ds[0][0]+.25<ds[1][0]):reverse[i]=ds[0][1]
  pairs=[[i,j] for i,j in reverse.items() if i<j and reverse.get(j)==i]
  zones={k:self.area(k) for k in self.rooms if k in self.drawn or k in self.entry}
  save=dict(era=self.era,bounds=[3795,2237],rooms=self.rooms_out,labels=centroids,portals=raw,pairs=pairs,zones=zones)
  write('data/regions.json',save)
  totals=dict(patch=self.source['patch'],scenes=len(sceneinfo),branches=len(labels),rings=sum(r['rings'] for r in sceneinfo.values()),vertices=sum(r['vertices'] for r in sceneinfo.values()),lowestAgreement=min(r['agreement'] for r in sceneinfo.values()),medianAgreement=statistics.median(r['agreement'] for r in sceneinfo.values()),transitionRecords=sum(map(len,self.entry.values())),uniqueEndpoints=len(self.placed),renderableEndpoints=len(raw),outsideFootprint=len(outside),unprojected=len(self.unplaced),paired=len(pairs),noFootprint=len(set(self.graph)-set(self.drawn)))
  write('reports/geometry.json',dict(summary=totals,sceneMeasurements=sceneinfo,absentFromFootprints=sorted(set(self.graph)-set(self.drawn)),withheldEndpoints=outside,unprojected=self.unplaced))
  print(totals)
  return totals

