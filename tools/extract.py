"""Optional rebuild. From the distribution folder, install json5 in a development environment
then run python tools/extract.py followed by python tools/build.py. Does not execute source JS."""
import pathlib,json,urllib.request,re
import json5
primary='https://raw.githubusercontent.com/betorzdev/pharloom-calculator/0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c/js/'
other='https://raw.githubusercontent.com/mrtinotano/SilksongCompletionMap/7ca07932f58a4ed4b81e409dfeae4cd59c9e2676/web/data/items.json'
def get(url):
 with urllib.request.urlopen(url,timeout=30) as res:return res.read().decode('utf-8')
def collect(fetch):
 d={}
 for name in 'map rooms graph spots collectibles data reelbugs how people journal journal-rooms gauntlets quests requires'.split():
  d[name]={}
  for k,v in re.findall(r'^  (?:const |SS\.)(\w+) = ([\[\{].*?);\n',fetch(primary+name+'.js'),re.M|re.S):
   if (k==name and len(v)<400) or k=='PLACE':continue
   try:x=json.loads(v)
   except json.JSONDecodeError:x=json5.loads(re.sub(r'\bundefined\b','null',v))
   d[name][k]=x
 d['comparison']=[{k:v[k] for k in ('id','room','cat','u','v')} for v in json.loads(fetch(other)) if v['cat'] in ['mask','spool','locket','flea','craftmetal','gate','ability','tool','crest','misc','memento']]
 base=primary[:-3]+'kb/data/game/'
 footprint=json.loads(fetch(base+'map-drawn.json'))['rooms']
 entrances=json.loads(fetch(base+'entrances.json'))
 pickups=json.loads(fetch(base+'pickups.json'))
 assert pickups['patch']==entrances['patch']=='1.1.33339'
 d['survey']={**entrances,'footprints':footprint,'sizes':pickups['sizes'],'records':pickups['records'],'npcs':pickups['npcs'],'gates':pickups['doors'],'objects':pickups['objects'],'fleas':pickups['fleas']}
 return d
if __name__=='__main__':pathlib.Path('raw.json').write_text(json.dumps(collect(get)),encoding='utf8')
