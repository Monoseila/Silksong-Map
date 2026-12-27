"""Third review. Project measured listening, merchant and area references."""
from pathlib import Path
import csv,json,math,sys
def read(p):return json.loads(Path(p).read_bytes())
def build(w):
 data=read(w/'revision-input.json')
 frame={k.lower():v for k,v in data['map']['map']['ROOMS'].items()}
 sizes=read(w/'pharloom-calculator_pickups.json')['sizes']
 out={}
 def add(ref,sc,name,title,kind='point'):
  digest,obs=read(w/'survey4'/(sc+'.json'))
  matches={tuple(p[1:3])for p in obs if p[0]==name}
  assert len(matches)==1,(sc,name,matches)
  a,b=matches.pop()
  u,v=sizes[sc];x,y,l,h,_=frame[sc]
  assert 0<=a<=u and 0<=b<=v
  out[ref]=dict(room=sc,feature=title,kind=kind,source='Room Atlas',relative=[round(a*100/u,2),round(b*100/v,2)],point=[round(x+l*a/u,2),round(y+h*(1-b/v),2)] if l*h else None,checksum=digest)
 for key,sc,name in [('bellhart','belltown','Song Region Standard'),('bottom','bonetown','Song Region - Act1/2'),('song','song_enclave','Song Region Act 1/2'),('shellgrave','shellgrave','Song Region'),('bonegrave','bonegrave','Song Region')]:
  add('discover:needolin:'+key+'#0',sc,name,'Needolin listening zone')
 for key in ['piece:38','piece:103','tools:weighted-belt']:
  add(key+'#0','bone_east_10_room','Shop Region','Mort’s shop interaction')
 for key in ['piece:38','piece:103']:
  add(key+'#1','coral_42','Thief NPC Shop','Grindle’s shop')
 add('tools:curveclaw#0','ant_merchant','Ant Merchant','Mottled Skarr’s shop')
 add('lore:birth#0','coral_tower_01','Coral Crust Lore Tablet','Coral Tower tablet')
 add('discover:miscellaneous:start#0','tut_01','hornet_starter_cage','Original cage in the opening cave')
 add('secret:trobbio#0','library_13','Trobbio','Trobbio’s original stage position','landmark')
 for key in ['sandsea','black','city']:
  for i,suffix in enumerate(['',' (1)',' (2)']):
   add('candidate:'+key+'#'+str(i),'cradle_02b','Inspect Region'+suffix,'Cradle inspection zone','candidate')
 Path('tools/third-survey.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':build(Path(sys.argv[1]))
