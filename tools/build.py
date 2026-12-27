"""Run from distribution root. Input from extract.py. Never evaluates JavaScript."""
from pathlib import Path
import collections, re, math, json, hashlib, statistics
def read(f):return json.loads(Path(f).read_text(encoding='utf8'))
def save(f,x):Path('data/'+f+'.json').write_text(json.dumps(x,ensure_ascii=False,separators=(',',':')),encoding='utf8')
d=read('raw.json')
s=d['spots'];c=d['collectibles'];m=d['map']['map'];xy=s['XY'];ref=read('tools/reference.json')
areas={k:v['en'] for k,v in c['AREAS'].items()}
names=dict(zip(m['ZONES'],"The Abyss|Hunter's March|Putrified Ducts|Memorium|Scourer's Fort|Gamorga|Clambite Cove|The Pillars|The Salty Shell|Sharpshoal Reef|Twin Isles|Saltbreak Manor|Bellhart|Blasted Steps|The Marrow|Bone Bottom|Lost Verdania|Cogwork Core|Sands of Karak|The Cradle|Wormways|Deep Docks|Sinner's Road|The Mist|The Dauntilus|Greymoor|High Halls|Drowned Depths|Whispering Vaults|Mount Fay|Pharloom Bay|Shellwood|The Slab|Choral Chambers|Grand Gate|Surface|Bilewater|Moss Grotto|Underworks|Whiteward|Weavenest Atla|Far Fields|Wisp Thicket".split('|')))
assert len(names)==43 and names['Tut']=='Moss Grotto'
rooms={k.lower():v for k,v in m['ROOMS'].items()}
doors={k.lower():v.lower() for k,v in d['rooms']['ENTRANCE'].items()}
def lookup(sc):
 k=doors.get(sc.lower(),sc.lower())
 while k not in rooms and '_' in k:k=k.rsplit('_',1)[0]
 return rooms.get(k)
def center(r):return [round(r[0]+r[2]/2,2),round(r[1]+r[3]/2,2)]
def region(sc,p):
 r=lookup(sc)
 if not r:
  match=[r for r in rooms.values() if r[0]<=p[0]<=r[0]+r[2] and r[1]<=p[1]<=r[1]+r[3]]
  if not match:return 'Unverified'
  r=min(match,key=lambda r:r[2]*r[3])
 return names.get(r[4],'Unverified')
def label(x):return ' '.join(y if y in ('of','the','and','at') and i else y.capitalize() for i,y in enumerate(x.split('-')))
book={v['id']:v['name']['en'] for v in d['journal']['BOOK']}
def foe(k):
 for slug in sorted(book,key=len,reverse=True):
  if k==slug or k.startswith(slug+'-'):return book[slug]
 return {'first-sinner':'The First Sinner'}.get(k,label(k))
def npc(k):return d['how']['NPCS'].get(k,{}).get('en',label(k))
def guid(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()[:18]
markers=[];missing=[];dups=[];seen=set()
def add(key,cat,name,scene='',point=None,area='',act=None,score='',desc='',sub='',uid=None,req=None,alts=None,src=None):
 sc=scene or ''
 p=point or xy.get(key)
 acc='Source point'
 if not p and lookup(sc):p=center(lookup(sc));acc='Room anchor'
 if not p:
  missing.append((cat,key,name,sc));return
 reg=areas.get(area) or region(sc,p)
 if sc.lower()=='organ_01':reg='Exhaust Organ'
 if sc.lower()=='song_enclave':reg='Songclave'
 if sc.lower() in ['ant_queen','memory_ant_queen']:reg="Hunter's March"
 if sc.lower().startswith('coral_tower'):reg='Coral Tower'
 code=uid or key
 if code in seen:
  old=next(i for i in markers if i['id']==code)
  if p not in old['pos']:
   old['pos'].append(p);old['other'].append([reg,'Alternate site',sc])
  dups.append(key);return
 seen.add(code)
 needs=list(req or [])
 if act in [1,2,3]:needs.append('Act '+str(act))
 for x in d['requires']['MARKS'].get(key,[]):
  txt=(x.get('name') or {}).get('en','')
  if txt and not txt.startswith('ACT '):needs.append(txt)
 more=list(alts or [])
 if key in s['ALSO']:
  site=s['ALSO'][key][0]
  opt=next((v for k,v in xy.items() if k.startswith(key+':') and not k.endswith(':act3')),None)
  if opt or lookup(site):more.append([site,opt or center(lookup(site)),'Alternate site'])
 if key+':act3' in xy:more.append([sc,xy[key+':act3'],'Act 3'])
 if key in s['PLACES']:
  for entry in s['PLACES'][key]['at']:
   site=entry[0];pt=xy.get(key+':'+site)
   if pt:more.append([site,pt,'Alternate site'])
 points=[p]
 other=[]
 for loc,at,hint in more:
  if at and at not in points:
   points.append(at);other.append([region(loc,at),hint,loc])
 markers.append(dict(id=code,source=key,original=src or name,name=name,cat=cat,sub=sub,region=reg,scene=sc,pos=points,other=other,accuracy=acc,description=desc or (cat+' in '+reg+'.'),requirements=list(dict.fromkeys(needs)),score=score))
def how(group,k):
 rows=d['how']['HOW'][group]
 if isinstance(rows,dict):rows=rows.get(k,[])
 result=[]
 for v in rows:
  info=[]
  for f in ['vendor','npc','by']:
   if v.get(f):info.append(npc(v[f]))
  if 'wish' in v:info.append(c['WISHES'][v['wish']][4]['en'])
  if v.get('foe'):info.append('Defeat '+foe(v['foe']))
  for f,t in [('price','Rosaries'),('paleOil','Pale Oil'),('craftmetal','Craftmetal')]:
   if v.get(f):info.append(str(v[f])+' '+t)
  if v.get('act'):info.append('Act '+str(v['act']))
  if info:result.append(' · '.join(info))
 return ' / '.join(result)
for kind,x,y,scene,*_ in m['PINS']:
 cat={'bench':'Bench','bellway':'Bellway Station','ventrica':'Ventrica Station','caravan':'Flea Caravan','seaswimmer':'Seaswimmer'}[kind]
 add(kind+':'+scene+':'+str(x)+'-'+str(y),cat,cat,scene,[x,y],uid=kind+':'+str(x)+'-'+str(y),desc={'bench':'Rest point. Some benches require a toll or a change in world state.','bellway':'Travel stop on the Bell Beast network.','ventrica':'Citadel transport station.'}.get(kind,''))
pnames={'flea':'Lost Flea','needle':'Needle Upgrade','old-heart':'Old Heart'}
for i,(kind,act,cond,area,*etc) in enumerate(c['PIECES']):
 cat=pnames.get(kind,label(kind));name=etc[0]['en'] if etc else cat
 if kind=='needle':name=d['data']['NEEDLES'][i-98]['name']['en']
 score={'mask-shard':'mask','spool-fragment':'spool','needle':'needle','silk-heart':'heart','tool-pouch':'pouch','crafting-kit':'kit'}.get(kind,'')
 add('piece:'+str(i),cat,name,s['AT']['pieces'].get(str(i)),area=area,act=act,score=score,desc=how('pieces',str(i)),uid='piece:'+guid(cond),src=kind)
dlc=['saltpillo','linecaster','salt-satchel','deep-pearl','trextant','seafarer']
for group,cat in [('tools','Tool'),('crests','Crest'),('arts','Ability'),('skills','Silk Skill')]:
 for v in d['data'][group.upper()]:
  k=v['id']
  if k=='hunter':continue
  key=group+':'+k;act,area=c['WHERE'][group].get(k,[None,None])
  score={'crests':'crest','skills':'skill','arts':'ability','tools':'tool'}[group]
  if group=='arts' and k not in 'needolin swift-step cling-grip clawline silk-soar sylphsong needle-strike'.split():score=''
  if group=='tools' and k not in [t[0] for t in c['COUNTED']]:score=''
  if k in dlc:score='sea-'+score
  alts=[]
  if k=='silkshot':
   for variant,_,scene,actnum in s['VARIANTS'][key]['at'][1:]:alts.append([scene,xy.get(key+':'+variant),label(variant)+' · Act '+str(actnum)])
  add(key,cat,v['name']['en']+(' Crest' if group=='crests' else ''),s['AT'][group][k],area=area,act=act,score=score,desc=how(group,k),alts=alts,src=k)
add('everbloom','Everbloom','Everbloom',s['AT']['everbloom'],act=3,score='item',desc=how('everbloom',''))
mapping={'wall':'Breakable Surface','lever':'Lever','masked':'Hidden Passage','map':'Area Map','rosary-cache':'Rosary Cache','shard-cache':'Shell Shards','bead':'Rosary','shards':'Shard Bundle','rosaries':'Rosary String','gate':'Gate','lock':'Locked Door','keyitem':'Key Item','key':'Key','silkwall':'Silk Wall','eva':'Upgrade','plate':'Pressure Plate','spawn':'Enemy Encounter','bellhome':'Bellhome Furnishing'}
for i,(k,act,cond,sc,*etc) in enumerate(s['EXTRAS']):
 cat=mapping.get(k,label(k));more=etc[1] if len(etc)>1 else {}
 name=(etc and etc[0] and etc[0]['en']) or cat
 if k=='spawn' and name=='Void Mass':cat=name
 if k=='eva':name={'hunter-2':'Hunter Crest · II','hunter-3':'Hunter Crest · III','vest-yellow':'Vesticrest · Yellow','vest-blue':'Vesticrest · Blue'}[more['reward']]
 if k=='gate' and 'Song_Gate' in str(cond):cat='Gate';name='Song Gate'
 if k=='rosaries' and 'String' not in name:cat='Rosary Necklace'
 detail=[]
 if more.get('shop'):detail.append(npc(more['shop']))
 if more.get('price'):detail.append(str(more['price'])+' Rosaries')
 if more.get('gone')=='act3':detail.append('Unavailable in Act 3')
 if more.get('slots'):detail.append(str(more['slots'])+' slots')
 if k=='masked':detail.append('Concealed map section. The trigger may be inside the passage.')
 if k=='wall':detail.append('Inspect this surface for a breakable section. Some barriers only open from one side.')
 add('extra:'+str(i),cat,name,sc,act=act,desc=' · '.join(detail),sub=k,uid='extra:'+guid([k,cond]),src=k)
for key,scene,_,act,*_ in s['BOSSES']:
 add('boss:'+key,'Boss',foe(key),scene,act=act,src=key,desc='Boss encounter. Repeat encounters have separate locations.')
for g in d['gauntlets']['GAUNTLETS']:
 if g['id'] in [b[0] for b in s['BOSSES']]:continue
 add('gaunt:'+g['id'],'Arena Battle',(g.get('place') or {}).get('en') or 'Arena Battle',g['scene'],area=g['area'],act=g.get('act'),desc=str(len(g['waves']))+' waves of enemies.')
for j in d['journal']['BOOK']:
 key='journal:'+j['id'];zones=d['journal-rooms']['journalRooms'].get(j['key'],[])
 p=xy.get(key);sc=zones[0][0] if zones and not p else ''
 alt=[[q[0],xy[key+':'+q[0].lower()],'Alternate habitat'] for q in zones if key+':'+q[0].lower() in xy]
 add(key,'Journal Entry',j['name']['en'],sc,desc='Hunter’s Journal'+(' · '+str(j['kills'])+' kills' if j.get('kills') else '')+'. Representative location.',alts=alt,src=j['id'])
for v in d['people']['PEOPLE']:
 for scene,*coords in v['spots']:
  x,y=(coords or [None,None])[:2]
  add('npc:'+v['id']+':'+scene+':'+str(x),'NPC',v['name']['en'],scene,[x,y] if x else None,desc='Possible encounter. Availability depends on story and quest progress.')
for k,sc in s['PEOPLE'].items():add('person:'+k,'NPC',npc(k),sc)
for k,scenes in s['VENDORS'].items():
 for i,sc in enumerate(scenes):add('shop:'+k+':'+str(i),'Vendor',npc(k),sc)
for k,pt in xy.items():
 if k.startswith('shakra:'):add(k,'Vendor','Shakra',point=pt,desc='Map seller. Her position changes as you explore.')
for k,sc,*_ in s['BELLS']:add('bell:'+k,'Bell Shrine','Bell Shrine',sc)
for k,giver in s['GIVER'].items():
 if not giver:continue
 _,name,link=giver
 if not link:add('giver:'+k,'NPC',name['en'],k.split(':')[0])
for k,pt in xy.items():
 if k.startswith('board:'):add(k,'Wishwall','Wishwall',k.split(':')[1])
for i,(kind,q,cond,scene,icon,title,*rest) in enumerate(s['TASKS']):
 v=d['quests']['CHAIN'].get(q,{})
 name=(title or v.get('name') or {}).get('en')
 if not name:missing.append(('Quest step','task:'+str(i),'No English name',scene));continue
 cat={'qitem':'Quest Item','goal':'Objective','wspot':'Wish Location'}[kind]
 add('task:'+str(i),cat,name,scene,act=s['GOAL_ACT'].get(str(i)),desc='Related quest · '+v.get('name',{}).get('en',name),uid='task:'+guid([q,kind,cond,scene,xy.get('task:'+str(i))]),sub=kind)
for item in c['WISHES']:
 group,act,cond,area,name=item[:5];q=cond[1][1] if cond[0]=='any' else cond[1];f=d['quests']['FROM'].get('Courier Bay Access' if q=='Courier Bay Access Pt2' else q,{})
 if group=='main-objectives':continue
 sc=f.get('board') or (f.get('npc') or [''])[0]
 site='board:'+sc if f.get('board') else 'giver:'+s['QUEST_GIVER'].get(q,sc)
 v=s['GIVER'].get(sc);p=xy.get(site) or (v and xy.get(v[2]))
 req=[x['name']['en'] for x in d['requires']['WISHES'].get(q,[]) if x.get('name')]
 add('wish:'+q,'Wish',name['en'],sc,p,act=act,sub=group,req=req,desc=label(group)+' wish'+(' · Wishwall' if f.get('board') else ' · '+v[1]['en'] if v else ''))
rb=d['reelbugs']
for bug in rb['BUGS']:
 k=bug['id'];sites=[[w[0],w[1:3],label(w[3])] for w in rb['WATERS'] if rb['GROUPS'].get(w[4],{}).get('bugs',{}).get(k,0)>0]
 if sites:add('fish:'+k,'Reelbug',bug['name']['en'],sites[0][0],sites[0][1],desc='Fishing habitat · '+sites[0][2]+'. Catch this species once at any listed habitat.',alts=sites[1:],req=['Linecaster'])
 else:missing.append(('Reelbug',k,bug['name']['en'],''))
for sc,x,y,kind,group,*_ in rb['WATERS']:add('water:'+guid([sc,x,y]),'Fishing Spot',label(kind)+' · Fishing Spot',sc,[x,y],req=['Linecaster'])
for sc,x,y,kind,group,k,*_ in rb['ONCE']:
 add('catch:'+guid([sc,x,y,k]),'Fishing Treasure',next((i['name']['en'] for i in rb['CATCHES'] if i['id']==k),label(k)),sc,[x,y],req=['Linecaster'])
# Compare two independent coordinate conventions using only unambiguous room matches.
errors=[]
weave={'Abyss_05':'Absolom','Bone_East_14b':'Cindril','Crawl_03':'Karn','Shadow_09':'Murglin','Tut_01b':'Atla'}
for i in d['comparison']:
 sc=i['room'];r=m['ROOMS'].get(sc)
 if not r or not r[2] or not r[3]:continue
 pt=[r[0]+r[2]*i['u'],r[1]+r[3]*(1-i['v'])]
 if i['cat']=='gate':
  if sc in weave and i['id'].endswith(':gate:hasNeedolin'):
   add('door:'+sc,'Needolin Door','Weavenest '+weave[sc],sc,[round(n,3) for n in pt],req=['Needolin'],desc='Play the Needolin at this entrance.',src=i['id'])
   markers[-1]['accuracy']='Projected gate'
  continue
 if i["cat"] not in ("mask","spool","locket","flea","craftmetal"):continue
 target={'mask':'Mask Shard','spool':'Spool Fragment','flea':'Lost Flea','locket':'Memory Locket','craftmetal':'Craftmetal'}[i['cat']]
 matches=[p for p in markers if p['cat']==target and p['accuracy']=='Source point' and p['scene'].lower()==sc.lower()]
 if len(matches)==1:errors.append(math.dist(pt,matches[0]['pos'][0]))
assert len(errors)==71 and statistics.median(errors)<.1 and max(errors)<4
for sc,_ in d['journal-rooms']['journalRooms']['NAME_LIFEBLOOD_FLY']:
 if sc not in ('Crawl_03','Crawl_09','Bonegrave'):continue
 add('cocoon:'+sc,'Plasmium Cocoon','Plasmium Cocoon',sc,act=None if sc=='Crawl_03' else 3,desc='Look for a blue glow. Breaking the cocoon releases Winged Lifeseeds.',req=["Alchemist’s Assistant, then rest outside the Wormways"] if sc=='Crawl_03' else [])
for marker in markers:
 if marker['scene'].lower()=='bonegrave':marker['region']='Bonegrave'
 if marker['source']=='piece:32':marker['region']='Whiteward'
 if marker['source']=='piece:108':marker['region']='Greymoor'
 if marker['source']=='piece:32':marker['description']='Balm for the Wounded · Find Sherma here. The wish starts in Songclave.'
 if marker['scene'].lower()=='halfway_01':marker['region']='Greymoor'
 if marker['source']=='tools:silkshot':marker['requirements'].append('Ruined Tool')
from geography import Survey
from revision import revise
survey=Survey(d,names)
geo=survey.build()
revision=revise(d,markers,survey,add,missing)
print('missing',len(missing),missing[:12], 'duplicates',len(dups),dups[:10])
print('eligible',collections.Counter(v['score'] for v in markers))
print('unknown',collections.Counter(v['cat'] for v in markers if v['region']=='Unverified'))
print('total',len(markers),'fallback',sum(v['accuracy']!='Source point' for v in markers))
save('markers',markers)
counts=collections.Counter(i['cat'] for i in markers)
extra={
'Points of Interest':'Bell Shrine|Flea Caravan|Seaswimmer|Lift|Wishwall',
'Collectibles':'Old Heart|Melody|Bellhome Furnishing',
'Items':'Rosary Cache|Rosary Necklace|Mossberry|Key|Key Item|Silk Cocoon',
'Equipment':'Everbloom|Needle Upgrade|Tool Pouch|Crafting Kit',
'Enemies':'Enemy Encounter','Quests':'Wish Location','Other':'Pressure Plate|Gate|Hidden Passage'}
groups={k:list(v)+extra[k].split('|') for k,v in ref.items()}
groups['Fishing']=['Fishing Spot','Fishing Treasure']
assert not set(counts)-set(sum(groups.values(),[]))
save('categories',groups)
save('completion',dict(**revision,legacy=100,current=107,groups={'mask':4,'spool':2},equivalents={'tools:'+t[0]:['tools:'+k for k in t[1:]] for t in c['COUNTED'] if len(t)>1},offMap={'evolution':'Evolved Seafarer Crest'}))
positions=[tuple(p) for i in markers for p in i['pos']]
assert all(0<=x<=3795 and 0<=y<=2237 for x,y in positions)
assert len(set(i['id'] for i in markers))==len(markers)
assert all(i['cat'] and i['region'] and i['name'] and i['description'] for i in markers)
eligible=[i for i in markers if i['score']]
assert len(eligible)==130 and sum(not i['score'].startswith('sea-') for i in eligible)==124
save('sources',dict(source='https://github.com/betorzdev/pharloom-calculator',revision='0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c',secondary='https://github.com/mrtinotano/SilksongCompletionMap/tree/7ca07932f58a4ed4b81e409dfeae4cd59c9e2676',coordinates='3795 x 2237, pixels from top left',verification='Source-indexed, not field-tested. Category determines icon. Empty score means excluded or unverified.',version=2))
report=f"""# Data validation

{len(markers):,} unique entries, {len(positions):,} placements, {len(set(positions)):,} distinct XY pairs. {geo['scenes']} vector footprints, {geo['branches']} labeled areas. 17 duplicate Shakra rows merged. {len(dups)} repeated source identities combined (including the two world states of one bench). Alternative sites and co-located objectives share space, not necessarily progress. No duplicate output IDs, coordinates outside the frame, blank names, blank summaries or missing categories. All {len(eligible)} mapped completion inputs checked against rule totals. An additional off-map point is tracked separately.

**Scope.** All 50 capture categories are present. The five formerly empty filters contain independent records. See geography.md for their scope. Counts include separate encounters, sources with different taxonomies and new filters, so subtracting the two aggregate totals would misstate coverage. No marker-by-marker comparison to MapGenie is possible. Missing or unmatched content includes some lore, global achievement conditions without a physical site, Easter eggs, two unmatched Plasmium Cocoon sites, some vendors and Act-specific entries. Some contents are filed differently, such as Rosary Caches, Needle Upgrades and Bell Shrines.

**Cross-check.** I compared {len(errors)} unique scene/category matches against SilksongCompletionMap. Projecting the normalized horizontal coordinate into room width and inverting the vertical coordinate produced a median deviation of {statistics.median(errors):.3f} map pixels and maximum {max(errors):.3f}. Only five Weavenest entrances with matching connections use that transform in production. The other Needolin checks can be unrelated interactions. Three cocoon rooms use Winged Lifeseed habitat records corroborated by the wiki. No Gamorga cocoon point was assumed.\n\n**Placement.** {sum(i['accuracy']=='Room anchor' for i in markers)} primary room anchors, including {sum(i['accuracy']=='Room anchor' for i in eligible)} completion entries. These use a source room center or interior anchor. See marker_audit.json for the 302 reviewed records. Interior entrances, memory access points, achievement sites and related landmarks mark approaches or encounters. Regions are assigned from source area tags, room branches and containing bounds. They can disagree on borders or in subareas. The Act switch changes mapped room variants. Contours represent mapped footprints. They omit platform collision and traversal conditions. Names use English fields and category labels for unnamed objects. Short factual hints replace unavailable or copyrighted prose. Optional art and exhaustive requirements are unavailable. No in-game visual sweep or independent English string comparison for every record was possible.

## Reference comparison

| Group | Category | Capture | Imported | Difference |
|---|---|---:|---:|---:|
"""
for g,cats in groups.items():
 for cat in cats:
  n=ref.get(g,{}).get(cat)
  report+=f"| {g} | {cat} | {n if n!=None else '—'} | {counts[cat]} | {counts[cat]-n if n!=None else '—'} |\n"
report+='\n## Excluded for lack of a usable site or name\n\n'+str(missing)+'\n\n## Overlapping points\n\nFull list in overlaps.json, keyed by coordinate. Distinct objects sharing a room, reward source or arena are retained. Some similar records across indexes may still describe the same visit.\n'
Path('reports/data_validation.md').write_text(report,encoding='utf8')
same=collections.defaultdict(list)
for i in markers:
 for p in i['pos']:same[str(p)].append(i['id'])
Path('reports/overlaps.json').write_text(json.dumps({k:v for k,v in same.items() if len(v)>1},indent=1))
print(geo['scenes'],geo['paired'],len(positions))
