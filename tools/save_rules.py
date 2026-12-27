"""Build a restricted identifier-only index from the same MIT survey as the map."""
import sys,json,collections
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_bytes())
ms=json.loads(Path('data/markers.json').read_bytes())
co=d['collectibles'];s=d['spots']
anchors={}
out={};ids={m['source']:m['id'] for m in ms}
def add(k,c):
 if k in ids and c:out[ids[k]]=c
for cat,items in [('piece',co['PIECES']),('extra',s['EXTRAS']),('task',s['TASKS'])]:
 for i,v in enumerate(items):add(cat+':'+str(i),v[2])
for k,names in co['TOOLS'].items():add('tools:'+k,['any',*(['tool',n]for n in names)])
for k,name in co['CRESTS'].items():add('crests:'+k,['crest',name])
for k,name in co['JOURNAL'].items():add('journal:'+k,['journal',name])
for v in d['reelbugs']['BUGS']:add('fish:'+v['id'],['reel',v['save']])
for v in d['gauntlets']['GAUNTLETS']:add('gaunt:'+v['id'],v.get('done'))
for k,sc,rule,*_ in s['BOSSES']:add('boss:'+k,rule)
for v in s['BELLS']:add('bell:'+v[0],['flag',v[0]])
for v in co['WISHES']:
 if v[2][0]=='quest':add('wish:'+v[2][1],v[2])
for k in ids:
 if k.startswith('wish:') and ids[k] not in out and k[5:] in s['GIVER']:add(k,['quest',k[5:]])
for v in d['map']['map']['PINS']:
 cat,x,y,sc=v[:4];k=f'{cat}:{sc}:{x}-{y}'
 if cat in ('bellway','ventrica','seaswimmer') and len(v)>4:add(k,v[4])
 if cat=='bench':
  # Only explicit paid unlocks or a named respawn bench. A visited room alone is insufficient.
  conditions=[]
  if len(v)>4 and v[4] and v[4][0]=='bool' and 'toll' in v[4][2].lower():conditions.append(v[4])
  for name,p in s['SEATS'].get(sc.lower(),{}).items():
   if 'bench' in name.lower() and (x-p[0])**2+(y-p[1])**2<36:conditions.append(['seat',sc,name])
  if v[3]=='Belltown_Room_Spare':conditions.append(['seat',sc,'RestBench'])
  if conditions:add(k,['any',*conditions])
for m in ms:
 if m['cat']!='Bench' or m.get('display') or m.get('outside'):continue
 sc=m['scene'];key=sc+'|RestBench';p=s['SEATS'].get(sc.lower(),{}).get('RestBench')
 if not p:continue
 if (m['pos'][0][0]-p[0])**2+(m['pos'][0][1]-p[1])**2<36:
  anchors[key]=m['pos'][0]
Path('data/respawn.json').write_text(json.dumps(anchors,separators=(',',':')),encoding='utf8')
for group,flags in [('skills',dict(zip('silkspear thread-storm cross-stitch sharpdart rune-rage pale-nails'.split(),'hasNeedleThrow hasThreadSphere hasParry hasSilkCharge hasSilkBomb hasSilkBossNeedle'.split()))),('arts',dict(zip('needle-strike swift-step cling-grip clawline silk-soar sylphsong needolin drifters-cloak faydown-cloak beastling-call elegy-of-the-deep'.split(),'hasChargeSlash hasDash hasWalljump hasHarpoonDash hasSuperJump HasBoundCrestUpgrader hasNeedolin hasBrolly hasDoubleJump UnlockedFastTravelTeleport hasNeedolinMemoryPowerup'.split())))]:
 for k,flag in flags.items():add(group+':'+k,['flag',flag])
add('everbloom',['held','White Flower'])
def reliable(c):
 if c[0] in ('all','any'):return len(c)>1 and all(reliable(p)for p in c[1:])
 return c[0] in 'flag min is quest bool visited journal kills relic memento held crest tool steel int geo seat reel'.split()
out={k:v for k,v in out.items()if reliable(v)}
print(len(out),collections.Counter(k.split(':')[0]for k in ids if ids[k] in out))
Path('data/game.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf8')
