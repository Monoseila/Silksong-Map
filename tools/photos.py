"""Reapply the user-supplied screenshot survey to a completed map build. Then run node tools/spacing.mjs."""
import csv,json,collections
from pathlib import Path
import locator
def read(p):return json.loads(Path(p).read_bytes())
def write(p,d):Path(p).write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf8')
ms=read('data/markers.json')
sites=read('reports/sites.json')['placements']
index={(s['id'],s['site']):s for s in sites}
markers={m['id']:m for m in ms}
updates={}
report=[]
for key,row in read('tools/photo-refs.json').items():
 m=markers[row['id']];n=row['index'];k=str(n);s=index[m['id'],n]
 assert m['locator'][k]==key and m['confidence'][n]=='Approximate'
 position=row['refs'][0]['point']
 assert s['display'] in [row['previous'],position]
 m.setdefault('photos',{})[k]={f:row[f] for f in ('previous','adjusted','refs')}
 if row['adjusted']:
  method='Screenshot reference in the same room, approximate'
  m.setdefault('display',{})[k]={'point':position,'method':method}
  s.update(display=position,status='Screenshot reference',reference=method)
  updates[m['id'],n]=position
 report.append([key,'Ajustada' if row['adjusted'] else 'Para conferir',m['name'],m['region'] if not n else m['other'][n-1][0],s['scene'],*row['previous'],*s['display'],' | '.join(p['time']+' · '+p['symbol']+' · '+str(p['point']) for p in row['refs'])])
with Path('reports/revisao-fotos.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.writer(f,delimiter=';');w.writerow(['Código','Resultado','Nome','Região','Sala','X anterior','Y anterior','X atual','Y atual','Captura HHMMSS · símbolo · XY projetado']);w.writerows(report)
for filename in ['discovery','review_182','misc_review','offsets_89']:
 p=Path('reports/'+filename+'.csv')
 with p.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
 for r in rows:
  key=(r.get('id',r.get('Marker ID')),int(r.get('site',1))-1)
  if key not in updates:continue
  x,y=updates[key]
  if 'map_x' in r:r.update(map_x=x,map_y=y)
  elif 'display_x' in r:r.update(display_x=x,display_y=y)
  elif 'Map X' in r:r.update({'Map X':x,'Map Y':y,'Display method':'Screenshot reference in the same room, approximate'})
 with p.open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
locator.write(ms)
write('data/markers.json',ms)
write('reports/sites.json',dict(summary=collections.Counter(i['status']for i in sites),placements=sites))
print(len(updates),'adjusted,',len(report)-len(updates),'additional comparisons')
