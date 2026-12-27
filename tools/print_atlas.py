"""Export two standalone, zoomable reference sheets from the built vector data."""
from pathlib import Path
from html import escape
import json,re
g=json.loads(Path('data/regions.json').read_bytes())
import base64
font=base64.b64encode(Path('frontend/cinzel.woff2').read_bytes()).decode()
def tint(h):return '#%02x%02x%02x'%tuple(round(c*.66+255*.34)for c in bytes.fromhex(h[1:]))
for late,act in [(0,'Acts 1 and 2'),(1,'Act 3')]:
 def active(sc):return g['era'].get(sc,late)==late
 out=['<svg xmlns="http://www.w3.org/2000/svg" width="7590" height="4474" viewBox="0 0 3795 2237">',
      '<title>Pharloom · '+act+'</title>','<desc>Original reference cartography based on Pharloom Calculator by Albert (betorzdev), game geography © Team Cherry. See reports/geography.md for limitations and credits.</desc>',
      '<rect width="3795" height="2237" fill="#090e18"/>',
      '<g font-family="Segoe UI,Arial,sans-serif" fill="#d2deea"><text x="108" y="107" font-family="Georgia,serif" letter-spacing="8" font-size="49" fill="#f6ebd8">PHARLOOM</text>',
      '<text x="111" y="150" font-size="20" letter-spacing="3" fill="#e8bd82">SILKSONG  /  '+act.upper()+'</text>',
      '<text x="111" y="185" font-size="16" fill="#96adbd">Room survey  ·  1.1.33339</text></g>',
      '<style>@font-face{font-family:Cinzel;src:url(data:font/woff2;base64,'+font+')}</style>','<g fill-rule="evenodd">']
 for j in g['layouts'][late]:
  a=g['surfaces'][j]
  out.append(f'<path fill="{a["fill"]}" d="{a["shape"]}"><title>{escape(a["name"])}</title></path>')
  for color,path in a['sections']+a['borders']:
   out.append(f'<path fill="{color}" d="{path}"/>')
 out+=['</g>','<g stroke="#0a121d" stroke-width=".72">']
 paired=set(sum(g['pairs'],[]))
 marks=[]
 for i,(sc,dst,gate,x,y) in enumerate(g['portals']):
  if not active(sc) or not active(dst):continue
  title='<title>'+escape(sc+' → '+dst+' / '+gate)+'</title>'
  marks.append((x,y))
  if gate.startswith('door'):out.append(f'<path fill="#ffda94" d="M{x},{y}m0,-3.3 2.8,3.3 -2.8,3.3 -2.8,-3.3Z">{title}</path>')
  else:
   style='r="1.45" fill="#e9f4ff"' if i in paired else 'r="1.7" fill="#0a121d" stroke="#dbe8ee"'
   out.append(f'<circle cx="{x}" cy="{y}" {style}>{title}</circle>')
 out+=['</g>','<g font-family="Cinzel,Georgia,serif" text-anchor="middle" font-weight="600" font-size="12" letter-spacing=".6">']
 used=[]
 for j in g['layouts'][late]:
  a=g['surfaces'][j]
  name=a['name']
  hw=5.1*len(name)
  def conflict(point):
   x,y,r=point
   return 1000*sum(abs(u-x)<w+hw and abs(v-y)<16 for u,v,w in used)+sum(abs(u-x)<hw and abs(v-y)<9 for u,v in marks)-min(r,20)*.07
  x,y,_=min(a['anchors'],key=conflict)
  used.append((x,y,hw))
  out.append(f'<text x="{x}" y="{y+4}" fill="{tint(a["edge"])}">{escape(name.upper())}</text>')
 out+=['</g>','''<g font-family="Segoe UI,Arial,sans-serif" font-size="18" fill="#c5d6df">
 <path d="M120 1946l7 9 -7 9 -7 -9Z" fill="#ffda94"/><text x="150" y="1961">Door</text>
 <path d="M112 1993h0" stroke="#e9f4ff" stroke-width="2"/><circle cx="112" cy="1993" r="4"/><circle cx="128" cy="1993" r="4"/><text x="150" y="1999">Paired exits</text>
 <circle cx="120" cy="2031" r="5" stroke="#dbe8ee" fill="none" stroke-width="2"/><text x="150" y="2037">Unpaired transition</text>
 <text x="110" y="2090" fill="#91a5b5" font-size="16">Mapped footprints only. Access can depend on story progress.</text>
 <text x="110" y="2120" fill="#91a5b5" font-size="16">Source · Pharloom Calculator by Albert (betorzdev)    /    Game geography © Team Cherry</text>
 </g></svg>''']
 Path('Pharloom - '+act+'.svg').write_text('\n'.join(out),encoding='utf8')
 print(act,len(used),'labels',len(marks),'endpoints')

