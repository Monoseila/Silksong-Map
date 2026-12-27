from pathlib import Path
from collections import defaultdict
import json,sys,math
def read(p):return json.loads(Path(p).read_bytes())
def build(raw,pickups):
 frame={k.lower():v for k,v in raw['map']['map']['ROOMS'].items()}
 assert pickups['patch']==raw['survey']['patch']
 def project(sc,x,y):
  u,v=pickups['sizes'][sc]
  rel=[round(x/u*100,2),round(y/v*100,2)]
  if sc not in frame or not all(frame[sc][2:4]):return None,rel
  a,b,l,h,_=frame[sc]
  return [round(a+l*x/u,2),round(b+h*(1-y/v),2)],rel
 def terms(q):
  if not isinstance(q,list):return
  if q[0]=='bool':yield (q[1].lower(),q[2])
  else:
   for part in q[1:]:yield from terms(part)
 masks=defaultdict(list);points=defaultdict(list)
 index={(s.lower(),name):(x,y)for s,name,t,x,y in pickups['kept']['hidden'] if t=='bool'}
 for i,extra in enumerate(raw['spots']['EXTRAS']):
  if extra[0]!='masked':continue
  for sc,key in terms(extra[2]):
   if (sc,key) not in index or sc not in pickups['sizes']:continue
   coords,relative=project(sc,*index[sc,key])
   if min(relative)<0 or max(relative)>100:continue
   k='extra:'+str(i)
   if relative not in masks[k]:
    masks[k].append(relative)
    points[k].append([sc,coords])
 obs={}
 def add(k,sc,x,y,feature,kind='point',i=0):
  p,r=project(sc,x,y)
  assert min(r)>=0 and max(r)<=100
  rec=dict(room=sc,feature=feature,kind=kind,source='Calculator',relative=r)
  if p and kind!='local':rec['point']=p
  obs[k+'#'+str(i)]=rec
 for sc,slug in [('dust_05','mist-west'),('shadow_04','mist')]:
  row,=[a for a in pickups['doors']['wall'] if a[0].lower()==sc and a[1]=='Breakable Wall']
  add('discover:miscellaneous:'+slug,sc,*row[-2:],'Mist access wall')
 sc,_,_,x,y=pickups['pd']['BelltownHouseUnlocked'][0]
 add('poi:belltown_room_spare',sc,x,y,'Bellhome exterior door','match')
 for sc in ('coral_37','shadow_18','shadow_19'):
  pts=[pt for (area,name),pt in index.items() if area==sc]
  assert pts
  for n,(x,y) in enumerate(pts):add('reveal:'+sc,sc,x,y,'Concealed area · reveal reference','landmark',n)
 for slug,sc in [('reaper','greymoor_20c'),('wanderer','chapel_wanderer'),('beast','ant_19'),('cell','slab_10b')]:
  node,=[o for o in raw['comparison']if o['room'].lower()==sc and o['id'].split(':')[-1] in ('Crest Get Shrine','Shrine First Weaver NPC')]
  obs['discover:needolin:'+slug+'#0']=dict(room=sc,feature='Indoor shrine reference only',kind='local',source='SilksongCompletionMap',relative=[round(node['u']*100,2),round(node['v']*100,2)])
 return masks,obs,points
if __name__=='__main__':
 masks,obs,points=build(read(sys.argv[1]),read(sys.argv[2]))
 ids={m['source'] for m in read('data/markers.json') if m.get('also') and m['cat']=='Hidden Passage'}
 refs={k:v for k,v in masks.items() if k in ids}
 print('matched',len(refs),'of',len(ids),'mask records',sum(len(r) for r in refs.values()),'unmatched',ids-refs.keys())
 Path('tools/survey-checks.json').write_text(json.dumps(dict(reveals=refs,observations=obs,points={k:points[k]for k in refs}),indent=1),encoding='utf8')

