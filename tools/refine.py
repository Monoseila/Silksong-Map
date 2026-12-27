"""Second review. Keep item identity, progress and audit lineage across rebuilds."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json,math,csv

MISC='Miscellaneous'
def reset(ms,sites):
 # A second invocation starts from the same surface audit even for relocated quest records.
 idx={(s['id'],s['site']):s for s in sites}
 for m in ms:
  old=m.pop('beforeReview',None)
  if not old:continue
  for field in old['replace']:m.pop(field,None)
  m.update(old['fields'])
  for site in old['sites']:idx[site['id'],site['site']].update(site)

def apply(ms,sites,rooms,inside,interior,shared):
 obs=json.loads(Path('tools/location-evidence.json').read_bytes())
 supplement=json.loads(Path('tools/survey-checks.json').read_bytes())
 third=json.loads(Path('tools/third-survey.json').read_bytes())
 supplement['observations'].update({k:v for k,v in third.items() if v['kind']!='candidate'})
 for k,o in supplement['observations'].items():
  if o.get('point'):o['inside']=math.dist(o['point'],interior(o['room'],o['point']))<1
  obs[k]=o
 records={m['source']:m for m in ms}
 audit={(v['id'],v['site']):v for v in sites}
 before={(m['source'],n):list(m['pos'][n]) for m in ms for n,c in enumerate(m.get('confidence',[])) if c=='Approximate'}
 assert len(before)==182
 prior={(m['source'],n):(m['other'][n-1][2] if n else m['scene']) for m in ms for n in range(len(m['pos']))}
 initial=set(m['source'] for m in ms if MISC in [m['cat'],*m.get('also',[])])
 changes={}
 for n in range(1219,1240):
  key='extra:'+str(n)
  assert records[key]['cat']=='Hidden Passage' and records[key]['scene'].lower().startswith('bay_')
  shared(key,MISC,'Sea of Sorrow · concealed area. Inspect the nearby walls.','The survey identifies a map reveal region. The entry trigger is unknown.')
 labels={
  504:'Bellhart cellar · one-way wall',505:'Bellhart cellar · upper wall',506:'Bellhart cellar · lower passage',507:'Bellhart cellar · lower one-way wall',
  722:'Grand Gate · concealed entrance',852:'Fort · harpoon ring switch',926:'Pharloom Bay · one-way return',929:'Manor · Reelbug passage',
  977:'The Cradle · map vending machine and alternate pickup',1042:'Gamorga · Seaswimmer release lever',
  1317:'High Halls · hidden area inside the bank',1361:'Shellwood · concealed chamber',
  1456:'Drowned Depths · concealed wall',1467:'Submersible chamber · one-way wall',
  1468:'Fort entrance · breakable wall',1471:'Fort storeroom · breakable wall',1472:'Fort roof · breakable wall'}
 for n,note in labels.items():
  shared('extra:'+str(n),MISC,note+'.','Use the marked approach or room. The interaction position has not been established.')
 for key in ['tools:curveclaw','tools:weighted-belt','piece:38','piece:44','piece:103']:
  assert len(records[key]['pos'])==2
  shared(key,MISC,'Alternate acquisition. Use Next to see the other site. Both sites share one check.','Shop or pickup reference. Availability depends on progression.')
 # Alias memberships must still contribute only one check in All Content.
 assert sum(MISC in m.get('also',[]) for m in ms)==len(set(m['id']for m in ms if MISC in m.get('also',[])))
 for m in ms:
  if m['source'] in ['lore:murglin','lore:cindril']:
   m['description']=m['description'].split(' Pin marks')[0]
  if m['source'] in supplement['reveals']:
   m['revealRefs']=supplement['reveals'][m['source']]
   sc=m['scene'].lower()
   opts=supplement['points'][m['source']]
   valid=[p if room==sc and p and sc in rooms and inside(*p) and math.dist(p,interior(sc,p))<1 else None for room,p in opts]
   m['revealXY']=valid
   pts=[(math.dist(m['pos'][0],p),i,p) for i,p in enumerate(valid) if p]
   if pts and min(pts)[0]>.5:
    _,i,p=min(pts)
    obs[m['source']+'#0']=dict(room=sc,point=p,inside=True,kind='landmark',feature='Measured reveal area '+str(i+1)+' of '+str(len(opts)),source='Calculator',relative=m['revealRefs'][i])
  if m['source']=='discover:miscellaneous:mist':
   m['description']='Check the breakable wall west of the Bilewater Bellway. Inside the Mist, play the Needolin near the Silk Flies.'
  if m['source']=='discover:miscellaneous:mist-west':
   m['description']='Check the breakable wall in northwestern Sinner’s Road. The paths in the Mist change until Phantom is defeated.'
  if m['source']=='discover:needolin:sister':
   m['description']='Play beside the remains in the Putrified Ducts. The listening zone is in Aqueduct 06.'
  if m['source']=='discover:needolin:desk':
   m['description']='Play by the desk and remains in the Putrified Ducts.'
  if m['source']=='discover:miscellaneous:silk':
   m['description']='Check the row of ration machines. The individual working dispenser is uncertain.'
  if m['source']=='discover:miscellaneous:statue-west':m['name']='Orb chase · entrance statue'
  if m['source']=='discover:miscellaneous:statue-two':m['name']='Orb chase · statue near the flower'
  if m['source']=='discover:tablet:confess':m['description']='Visit the confessional in Underworks. The response changes with its condition.'
  if m['source']=='discover:needolin:crank':m['description']='Play beside the Undercrank above Exhaust Organ.'
  if m['source']=='discover:needolin:loam':m['description']='Play beside Loam’s remains at the treadmill after his death.'
 def create(key,name,hint,group):
  assert key not in records
  ident='discover:'+key
  m=dict(id=ident,source=ident,reference=key,original=name,name=name,cat=MISC,sub=group,description=hint,requirements=[],score='',pos=[],other=[],confidence=[],evidence='')
  records[key]=m
  ms.append(m)
 for key in sorted(obs):
  if not key.startswith('route:'):continue
  sc=obs[key]['room']
  create(key[:-2],'Boatbug ferry · '+rooms[sc][4],'Look for the ferry before acquiring the Seaswimmer. The two travel services operate at different stages of the journey.','Ferry')
 for sc,region in [('coral_37','Blasted Steps'),('shadow_18','Bilewater · northern chamber'),('shadow_19','Bilewater · eastern chamber')]:
  create('reveal:'+sc,'Concealed area · '+region,'Check this part of the room for a hidden section. The marker identifies the map reveal area. The way in is unverified.','Concealed area')
 for slug in ['upper','middle','lower','tall']:
  create('platform:'+slug,'Sliding platform · '+slug,'Hit the movable block to change its position. Next shows measured stops of this same platform.','Sliding platform')
 for slug,title,note in [
  ('gate','Gate to Verdania','Check the gate on the Greymoor side of the route to Verdania.'),
  ('palace','Palace entrance','Look for the upper doorway in the memory of Verdania.'),
  ('magnetite','Mount Fay · magnetite deposit','Inspect the mineral deposit in the mountain.'),
  ('cogs','Cogwork pillar puzzle','Look for the moveable cylinders. The pin marks the assembly, which has several levers.')]:
  create('other:'+slug,title,note,'Mechanism')
 # Apply an observation only where the scene and the object are identified.
 for k,o in obs.items():
  key,number=k.rsplit('#',1);n=int(number)
  if key=='other:flint':continue # unresolved placement outside the mapped footprint
  m=records[key];sc=o['room'];p=o.get('point')
  created=m['source']!=key
  if created:assert len(m['pos'])==n
  elif key not in changes and not key.startswith('discover:'):
   fields=['pos','display','other','accuracy','scene','region','siteEvidence','measuredLocal']
   changes[key]=dict(replace=fields,fields={a:deepcopy(m[a])for a in fields if a in m},sites=[deepcopy(audit[m['id'],i])for i in range(len(m['pos']))])
  desc=o['feature']+' · '+o['source']+'.'
  if p is None:
   assert not created
   desc+=' Interior measured separately. The map shows the approach.' if o['kind']!='local' else ' The precise listening position remains unknown.'
   if key=='lore:diet':
    m['siteEvidence']={'1':desc}
    m['measuredLocal']={'1':[sc,*o['relative']]}
  elif o['kind']=='match':
   assert math.dist(m['pos'][n],p)<=2
   if o['inside'] and str(n) not in m.get('display',{}) and inside(*m['pos'][n]):
    m['confidence'][n]='Confirmed'
   else:desc+=' The map reference is displaced or near a boundary.'
  else:
   assert sc in rooms
   good=bool(o['inside'] and inside(*p))
   a=rooms[sc][4]
   label='Platform stop' if key.startswith('platform:') else 'Object reference' if o['kind']=='landmark' else 'Surveyed object'
   if created:
    m['pos'].append(p)
    m['confidence'].append('Approximate')
    if n:m['other'].append([a,label,sc])
    v=dict(id=m['id'],site=n,priorAlert=False)
    sites.append(v)
   else:
    v=audit[m['id'],n]
    m['pos'][n]=p
    if n:m['other'][n-1]=[a,label,sc]
   if n==0:m.update(scene=sc,accuracy=label,region=a)
   refs=m.setdefault('display',{})
   refs.pop(str(n),None)
   q=p if good else interior(sc,p)
   method=None
   if not good:
    method='Nearest mapped interior of '+sc
    refs[str(n)]=dict(point=q,method=method)
    desc+=' The object projects outside the contour. The dot is a nearby reference.'
   if not refs:m.pop('display',None)
   m['confidence'][n]='Confirmed' if good and o['kind']=='point' else 'Approximate'
   if o['kind']=='landmark':desc+=' The specific interaction is uncertain.'
   v.update(scene=sc,source=p,foundIn=[sc] if o['inside'] else [],display=q,status='On measured surface' if good else 'Room reference',reference=method)
  m.setdefault('siteEvidence',{})[str(n)]=desc
  if 'relative' in o:m.setdefault('measuredLocal',{})[str(n)]=[sc,*o['relative']]
  if len(m['pos'])==1 and not created:m['evidence']=desc
  if not created and key in ('discover:miscellaneous:mist','discover:miscellaneous:mist-west'):m['accuracy']='Breakable wall'
 for key,old in changes.items():records[key]['beforeReview']=old
 for m in ms:
  if 'siteEvidence' in m and not m['evidence']:m['evidence']=m['siteEvidence']['0']
  if not m.get('confidence'):continue
  if m['source'] in ['discover:tablet:'+k for k in ['sandsea','black','city']]:
   m['description']+=' The three inspection zones, measured from the left and bottom, are '+', '.join(' / '.join(str(p)+'%' for p in third['candidate:city#'+str(i)]['relative']) for i in range(3))+'. Their individual texts are unverified.'
  if m['source']=='discover:miscellaneous:start':m['description']='Look for the broken cage in the lower part of the opening cavern.'
  if m['cat']=='Hidden Passage':
   m['evidence']='The survey locates a concealed area. Its reveal mask does not establish an entrance or trigger.'
  elif m.get('accuracy')=='Room reference' and 'siteEvidence' not in m:
   m['evidence']='Room only. The object or trigger has not been independently located.'
 with Path('reports/review_182.csv').open('w',newline='',encoding='utf-8-sig') as f:
  writer=csv.writer(f)
  writer.writerow(['id','name','site','old_x','old_y','source_x','source_y','display_x','display_y','confidence','basis','local_scene','left_percent','above_bottom_percent','prior_room','room','reveal_regions'])
  for (key,n),old in before.items():
   m=records[key];a=str(n)
   writer.writerow([m['id'],m['name'],n+1,*old,*m['pos'][n],*m.get('display',{}).get(a,{}).get('point',m['pos'][n]),m['confidence'][n],m.get('siteEvidence',{}).get(a,m['evidence']),*m.get('measuredLocal',{}).get(a,['','','']),prior[key,n],m['other'][n-1][2] if n else m['scene'],len(m.get('revealRefs',[]))])
 with Path('reports/misc_review.csv').open('w',newline='',encoding='utf-8-sig') as f:
  writer=csv.writer(f)
  writer.writerow(['id','name','classification','primary_filter','site','area','room','status','map_x','map_y','basis','hint'])
  for m in ms:
   if m['source'] in initial or MISC not in [m['cat'],*m.get('also',[])]:continue
   for n,level in enumerate(m['confidence']):
    a=str(n)
    area,_,room=m['other'][n-1] if n else [m['region'],m['accuracy'],m['scene']]
    writer.writerow([m['id'],m['name'],'shared' if m.get('also') else 'new',m['cat'],n+1,area,room,level,*m.get('display',{}).get(a,{}).get('point',m['pos'][n]),m.get('siteEvidence',{}).get(a,m['evidence']),m.get('detail',m['description'])])
 print('182 review',Counter(records[key]['confidence'][n] for key,n in before))
 print('New Misc',Counter('shared' if m.get('also') else 'new' for m in ms if m['source'] not in initial and MISC in [m['cat'],*m.get('also',[])]))

