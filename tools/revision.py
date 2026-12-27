"""Reconcile legacy room pins without changing stable save IDs or scoring."""
from collections import Counter
from pathlib import Path
import json,re,csv,math

def revise(d,markers,g,add,missing):
 z=d['survey'];s=d['spots'];xy=s['XY']
 keys={m['source']:m for m in markers}
 book={j['id']:j['key'] for j in d['journal']['BOOK']}
 comp={i['id'].lower():i for i in d['comparison']}
 aliases={};audit=[];new=[];achievements=[]
 localkeys={'task:51':'Collectable Item Pickup','extra:39':'Collectable Item Pickup','piece:122':'Collectable Item Pickup','tools:straight-pin':'Collectable Item Pickup Pin','piece:104':'Ladybug Craft Pickup','arts:drifters-cloak':'Seamstress','tools:volt-filament':'Collectable Item Pickup','tools:conchcutter':'Collectable Item Pickup Stand','piece:115':'Collectable Item Pickup Heart','piece:116':'Collectable Item Pickup','piece:114':'Collectable Item Pickup','tools:tacks':'Collectable Item Dustpilo','piece:41':'Collectable Item Pickup','tools:rosary-cannon':'Rosary Cannon Pickup','skills:cross-stitch':'Phantom','boss:phantom':'Phantom','piece:19':'Heart Piece','arts:needle-strike':'Pinstress','skills:rune-rage':'Shrine First Weaver NPC','piece:32':'Sherma Rescue NPC','piece:16':'Sprintmaster','npc:mr-mushroom:cradle_destroyed_challenge_01:None':'Mr Mushroom NPC'}
 def objects(cond,sc):
  if not isinstance(cond,list) or len(cond)<2:return
  if cond[0] in ['any','all']:
   for child in cond[1:]:yield from objects(child,sc)
  elif len(cond)>=3 and cond[0] in ['bool','int','geo'] and str(cond[1]).lower()==sc and cond[2] in z['objects'].get(sc,{}):
   yield cond[2],z['objects'][sc][cond[2]]
 def portals(sc):
  sites=g.access[sc]
  return [x for x in sites if x[2].startswith('door')] or sites
 for m in markers:
  if m['accuracy']!='Room anchor':continue
  k=m['source'];sc=m['scene'].lower();before=m['pos'][0]
  row=dict(id=m['id'],source=k,name=m['name'],scene=sc,original=before)
  evidence='No unique target measured. Retained original room reference.'
  site=k.lower()
  if k.startswith('wish:'):
   q=k[5:];f=d['quests']['FROM'].get('Courier Bay Access' if q=='Courier Bay Access Pt2' else q,{})
   site='board:'+sc if f.get('board') else 'giver:'+s['QUEST_GIVER'].get(q,sc).lower()
  native=[];local=None
  if k.startswith('extra:'):
   native=list(objects(s['EXTRAS'][int(k[6:])][2],sc))
  if k=='extra:904':native=[(name,[x,y]) for scene,name,x,y in z['gates']['gate'] if scene.lower()==sc and name=='Innerworks Trap Bridge Large']
  if k=='piece:83':native=[(name,[x,y]) for name,x,y in z['fleas'][sc]]
  if k.startswith('journal:') or k=='extra:52':
   rec='NAME_RHINO' if k=='extra:52' else book[k[8:]]
   native=[(rec,[x,y]) for scene,_,name,x,y in z['records'].get(rec,[]) if scene==sc and (x or y)]
  point=None
  if len(native)==1 and sc in z['sizes']:
   obj,(x,y)=native[0];w,h=z['sizes'][sc]
   if w*h and 0<=x<=w and 0<=y<=h and (x or y):
    point=g.project(sc,x,y)
    local=[x/w,y/h,'pickups / '+obj]
  comp_key='Crest Get Shrine' if m['cat']=='Crest' else localkeys.get(k,'')
  i=comp.get(sc+':'+comp_key.lower())
  if i and 0<=i['u']<=1 and 0<=i['v']<=1:local=[i['u'],i['v'],'SilksongCompletionMap / '+i['id']]
  if k.startswith('shop:shakra:'):
   kept=keys[k[5:]]
   assert kept['name']==m['name'] and kept['cat']==m['cat']
   kept.update(scene=m['scene'],region=m['region'])
   aliases[m['id']]=kept['id']
   m.update(pos=kept['pos'],accuracy='Merged duplicate')
   evidence=kept['id'];row['retained']=kept['id']
  elif site in xy:
   m['pos'][0]=xy[site]
   m['accuracy']='Wishwall' if site.startswith('board:') else 'Giver site'
   evidence='spots.XY / '+site
   if sc not in g.drawn:m['description']+=' The giver is indoors. This pin marks the approach.'
  elif k=='gaunt:unravelled':
   arena=keys['boss:the-unravelled']
   assert sc==arena['scene'].lower() and arena['pos'][0]==keys['piece:112']['pos'][0]
   m['pos'][0]=arena['pos'][0];m['accuracy']='Arena reference'
   evidence='boss:the-unravelled and piece:112 / Ward_02_Boss'
  elif point:
   m['pos'][0]=point;m['accuracy']='Projected object';evidence=local[2]
  elif sc not in g.drawn:
   target={'memory_ant_queen':'ant_queen','memory_coral_tower':'coral_tower_01','shellwood_11b_memory':'shellwood_11b'}.get(sc,sc)
   entries=portals(target)
   if entries:
    m['accuracy']='Memory access' if sc!=target else 'Interior entrance'
    evidence='entrances / '+target
    row['approaches']=entries
    m['pos'][0]=entries[0][1]
    for src,pt,gate in entries[1:]:
     if pt not in m['pos']:
      m['pos'].append(pt);m['other'].append([g.area(src),'Other entrance',src])
  if sc=='ant_08':
   m['description']+=' Enter the cellar through Halfway Home.'
  if local and not point:
   u,v,obj=local
   row['local']=dict(fromLeft=round(u*100,1),aboveBottom=round(v*100,1),evidence=obj)
   m['local']=row['local']
  row.update(result=m['accuracy'],position=m['pos'][0],evidence=evidence)
  audit.append(row)
 assert len(audit)==302 and len(aliases)==17
 markers[:]=[m for m in markers if m['id'] not in aliases]
 def pin(key,cat,name,scene,sites,accuracy,description,evidence,area='',req=None):
  assert sites and sites[0][1] and key not in keys
  add(key,cat,name,scene,sites[0][1],desc=description,req=req)
  m=markers[-1];assert m['id']==key
  m['accuracy']=accuracy
  if area:m['region']=area
  for src,pt,*_ in sites[1:]:
   if pt not in m['pos']:
    m['pos'].append(pt);m['other'].append([g.area(src),'Other entrance',src])
  keys[key]=m
  new.append(dict(id=key,category=cat,name=name,basis=evidence,accuracy=accuracy,points=m['pos']))
 def entrance(key,cat,name,sc,hint,req=None):
  sites=portals(sc)
  pin(key,cat,name,sc,sites,'Interior entrance',hint,'entrances / '+sc,{'organ_01':'Exhaust Organ','coral_tower_01':'Coral Tower'}.get(sc,g.area(sites[0][0])),req)
 def related(key,cat,name,site,hint,req=None):
  m=keys[site]
  pin(key,cat,name,m['scene'],[(m['scene'],m['pos'][0])],('Related site' if m['accuracy']=='Source point' else m['accuracy']),hint,site,m['region'],req)
  keys[key]['pos']+=m['pos'][1:]
  keys[key]['other']+=m['other']
 poi='Point of Interest'
 pin('poi:ruined-chapel',poi,'Ruined Chapel','Tut_03',[('tut_03',s['SEATS']['tut_03']['RestBench'])],'Bench reference','The bench marks this landmark.','SEATS / tut_03 / RestBench')
 for sc,name in [('belltown_room_spare','Bellhome'),('halfway_01','Halfway Home'),('bone_east_10_room',"Pilgrim’s Rest"),('room_pinstress',"Pinstress’s home"),('chapel_wanderer','Chapel of the Wanderer'),('ant_19','Chapel of the Beast'),('greymoor_20c','Chapel of the Reaper'),('under_20','Chapel of the Architect'),('organ_01','Exhaust Organ'),('coral_tower_01','Coral Tower'),('tut_04','Snail Shamans')]:
  entrance('poi:'+sc,poi,name,sc,'Access to '+name+'.')
 for slug,name,sc,hint in [('flame','Flickering Flame','tut_04','Look for the flame recipe in the Snail Shamans’ room.'),('aura','Anguished Aura','tut_04','Look for the aura recipe in the Snail Shamans’ room.'),('diet','Halfway Home scroll','halfway_01','Look for a scroll describing the flavours and scents of local creatures.'),('birth','Coral Tower verse','coral_tower_01','Look for the inscription about birth inside the tower.')]:
  entrance('lore:'+slug,'Lore',name,sc,hint)
 for slug,name,site,hint in [('cindril','Routes beyond Pharloom','door:Bone_East_14b','Inspect the rune inside Weavenest Cindril.'),('murglin','Weaver tools','door:Shadow_09','Look inside Weavenest Murglin for the verse about tools.')]:
  related('lore:'+slug,'Lore',name,site,hint+' Pin marks the Weavenest door.',['Needolin'])
 related('secret:trobbio','Easter Egg','Trobbio’s curtain call','boss:trobbio','After the fight, move away and turn back to catch Trobbio trying to leave. The pin identifies the arena.')
 for slug,name,hint in [('bed','Bellhome bed','Rest in the bed at home.'),('spa','Bellhome spa','Use the spa inside Bellhome.'),('gramophone','Gramophone distortion','Strike the gramophone while music plays.'),('display','Memento display','Inspect your mementos at home.')]:
  entrance('misc:'+slug,'Miscellaneous',name,'belltown_room_spare',hint,['Bellhome']+{'bed':[],'display':['Act 3','At least one memento'],'spa':['Personal Spa'],'gramophone':['Gramophone']}[slug])
 for sc,name,x,y in z['npcs']['Mapper Call Pole']:
  pt=g.project(sc,x,y)
  if pt:pin('misc:pole:'+sc,'Miscellaneous','Shakra call pole',sc,[(sc,pt)],'Projected object','Call Shakra at this pole.','pickups / Mapper Call Pole')
 def achievement(name,hint,site=None):
  key='achievement:'+re.sub('[^a-z0-9]+','-',name.lower())
  achievements.append(dict(id=key,name=name,description=hint,mapped=bool(site)))
  if site:related(key,'Achievement',name,site,hint+' Check separately when unlocked.')
 for name,boss in [('Liberated','bell-beast'),("Pharloom's Welcome",'lace'),('Servant','fourth-chorus'),('Fanatic','widow'),('Judge','last-judge'),('Last Dance','cogwork-dancers'),('Tragedian','trobbio'),('White Knight','lace-the-cradle'),('Grey Ghost','phantom'),('Heretic','first-sinner'),('Tyrant','crust-king-khann'),('Seed','nyleth'),('Diva','skarrsinger-karmelita'),('Lamenter','clover-dancers'),("Hero's Call",'lost-garmond'),('Fatal Resolve','pinstress'),('Daughter of the Depths','plasmidia')]:
  key='boss:'+boss
  achievement(name,'Win the '+keys[key]['name']+' fight in '+keys[key]['region']+'.',key)
 for name,hint,site in [
  ('Bonded','Obtain Beastling Call.','arts:beastling-call'),('Glutton','Complete the Grand Gourmand’s meal.','task:84'),("Trail's End",'Finish Shakra’s wish.','boss:shakra'),('Entwined','Complete the binding with Eva.','person:eva'),('Resident','Claim Bellhome.','extra:1429'),('Remembrance','Retrieve Everbloom in the memory. The pin marks the shamans.','everbloom'),('Keen Hunter','Complete Nuu’s wish.','giver:Halfway_01:hunter_fan'),('True Hunter','Collect the Hunter’s Memento.','extra:40'),('Weaver Queen','Bind Grand Mother Silk after the fight.','boss:grand-mother-silk'),('Snared Silk','Use the Soul Snare on Grand Mother Silk.','boss:grand-mother-silk'),('Twisted Child','Win against Grand Mother Silk with the curse active.','boss:grand-mother-silk'),('Sister of the Void','Free Pharloom by overcoming Lost Lace.','boss:lost-lace'),('Angler','Collect the Reeler’s Memento.','extra:1450')]:achievement(name,hint,site)
 for name,hint in [('Equipped','Get a tool.'),('Arsenal','Complete the tool collection.'),('Bound','Learn a Silk Skill.'),('Woven','Learn every Silk Skill.'),('Protected','Collect four Mask Shards.'),('Masked','Complete the Mask Shard collection.'),('Restored','Collect two Spool Fragments.'),('Extended','Collect every Spool Fragment.'),('Claimed','Get a crest.'),('Consumed','Complete the crest collection.'),('Regenerated','Find every Silk Heart.'),('Flea Finder','Rescue half of the lost fleas.'),('Fleafriend','Save every flea and collect the last reward.'),('Connected','Unlock the entire Bellway network.'),('Transported','Activate every Ventrica station.'),('Cartographer','Obtain every area map.'),('Granted','Fulfil a wish.'),('Harmonious','Assemble the Threefold Song.'),('Completion','Finish with 100% completion.'),('Speed Completion','Finish with 100% in less than 30 hours.'),('Speedrunner','Finish before the five-hour mark.'),('Steel Soul','Complete a Steel Soul run.'),('Steel Heart','Complete a Steel Soul run at 100%.'),('Passing of the Age','Complete the Herald’s wish before finishing.'),('Voyager','Obtain the Seaswimmer.'),('Marauder','Win against Captain Blueblood.')]:achievement(name,hint)
 assert len(set(i['id'] for i in achievements))==len(achievements)==56
 # Preserve the measured XY of a pickup even if the atlas omits the surrounding space.
 flags=[]
 for marker in markers:
  sc=marker['scene'].lower()
  if sc not in g.maps or marker['accuracy'] in ('Room anchor','Memory access','Interior entrance'):continue
  gap=g.separation(sc,marker['pos'][0])
  if gap>8:
   marker['outside']=True
   flags.append(dict(id=marker['id'],name=marker['name'],scene=sc,xy=marker['pos'][0],distance=round(gap,2)))
 for k in ['tools:threefold-pin','tools:voltvessels']:
  marker=keys[k];sc=marker['scene'].lower()
  x,y,w,h,_=g.rooms[sc]
  v,=[i for i in comp.values() if i['room'].lower()==sc and i['cat']=='tool']
  gap=math.dist([x+v['u']*w,y+(1-v['v'])*h],marker['pos'][0])
  assert gap<.1
  flag=next(f for f in flags if f['id']==marker['id'])
  flag.update(comparison=v['id'],difference=round(gap,4))
 print(len(flags),'marker offsets for review')
 with Path('reports/review_302.csv').open('w',encoding='utf-8-sig',newline='') as f:
  writer=csv.writer(f)
  writer.writerow(['Original ID','Source key','Name','Scene','Previous X','Previous Y','Current X','Current Y','Classification','Evidence','Local X % from left','Local Y % from bottom','Local evidence'])
  for r in audit:
   loc=r.get('local',{})
   writer.writerow([r['id'],r['source'],r['name'],r['scene'],*r['original'],*r['position'],r['result'],r['evidence'],loc.get('fromLeft',''),loc.get('aboveBottom',''),loc.get('evidence','')])
 counts=Counter(i['result'] for i in audit)
 print(counts,'local',sum('local' in i for i in audit))
 Path('reports/marker_audit.json').write_text(json.dumps(dict(summary=counts,offsetReview=flags,originalReview=audit,newMarkers=new,checklistOnly=[a for a in achievements if not a['mapped']]),ensure_ascii=False,indent=2),encoding='utf8')
 return dict(aliases=aliases,achievements=achievements)

