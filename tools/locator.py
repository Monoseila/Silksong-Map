"""Index only the original 148 amber sites, including alternate positions."""
from pathlib import Path
import csv,html,json,math
def write(ms):
 rows=[];ids={m['id']:m for m in ms}
 for j,(key,n,x,y) in enumerate(json.loads(Path('tools/previous-148.json').read_bytes()),1):
  code=f'P{j:03d}';m=ids[key];k=str(n);p=m['pos'][n]
  m.setdefault('locator',{})[k]=code
  region,_,sc=m['other'][n-1] if n else (m['region'],m['accuracy'],m['scene'])
  q=m.get('display',{}).get(k,{}).get('point',p)
  local=m.get('measuredLocal',{}).get(k)
  rel=m.get('revealRefs',[])
  if not local and rel and len(rel)==1:local=[sc,*rel[0]]
  confirmed=m['confidence'][n]=='Confirmed'
  info=m.get('siteEvidence',{}).get(k,m.get('evidence',''))
  if confirmed:why='Ponto de interação ou objeto medido.'
  elif m['cat']=='Hidden Passage':why='Área oculta. Entrada sem confirmação.'
  elif 'Interior measured' in info:why='O mapa mostra o acesso. A posição relativa é interna.'
  elif q!=p:why='Referência próxima. A medida original fica fora do contorno.'
  elif sc.lower()=='cradle_02b':why='Confira as três jaulas. A ordem dos textos é incerta.'
  elif local:why='Referência medida. Falta identificar a interação exata.'
  else:why='Confira a sala ou o ponto de referência indicado.'
  photos=m.get('photos',{}).get(k)
  if photos:
   times=', '.join(dict.fromkeys(p['time'] for p in photos['refs']))
   if photos['adjusted']:
    why='Ajuste por captura '+times+'. '+('Confira a entrada.' if m['cat']=='Hidden Passage' else 'Confira o ponto de interação.')
    info='Screenshot reference '+times+' · estimated from room contours. Original evidence: '+info
   else:why+=' Veja a referência da captura '+times+'.'
  status='Confirmada' if confirmed else 'Aproximada'
  label=m['name']
  if m['cat']=='Hidden Passage':label+=' · passagem oculta'
  pos=' — '.join([str(local[0]),f'{local[1]}% / {local[2]}%']) if local else ''
  if sc.lower()=='cradle_02b':
   zones=json.loads(Path('tools/third-survey.json').read_bytes())
   pos=' · '.join(' / '.join(str(v)+'%' for v in zones['candidate:city#'+str(i)]['relative']) for i in range(3))
  if rel and len(rel)>1:pos=' · '.join(f'{a}% / {b}%' for a,b in rel)
  rows.append([code,status,label,region,sc,n+1,*q,pos,why,*p,x,y,info,key,math.dist(p,[x,y])>.5])
 assert len(rows)==148
 headers=['Código','Situação','Nome','Região','Sala','Local','X mapa','Y mapa','Sala local e posição relativa','Como procurar','X fonte','Y fonte','X anterior','Y anterior','Evidência','ID','Deslocamento > 0,5']
 with Path('reports/locais-148.csv').open('w',encoding='utf-8-sig',newline='') as f:
  csv.writer(f,delimiter=';').writerows([headers,*rows])
 print('148 review',sum(r[1]=='Confirmada'for r in rows),'confirmed,',sum(r[-1] for r in rows),'moved > 0.5')
 body=[]
 for r in rows:
  a=[html.escape(str(v)) for v in r];code,status,name,reg,scene,site,x,y,pos,why=a[:10]
  body.append(f'<tr class="{status}"><td><a href="http://127.0.0.1:18742/#{code}">{code}</a><small>{status}</small></td><td><b>{name}</b><small>Local {site}</small></td><td>{reg}<small>{scene}</small></td><td>{x} / {y}</td><td>{why}<small>{pos}</small></td></tr>')
 Path('reports/locais-148.html').write_text("""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Pharloom · 148 locais</title>
 <style>*{box-sizing:border-box}body{background:#0b101a;color:#e9edf5;font:15px/1.5 'Segoe UI',sans-serif;margin:auto;max-width:1440px;padding:4vw}h1{font:36px Georgia;color:#ebce9d}p{max-width:860px;color:#bcc6d5}small{display:block;color:#a1b3c8;margin-top:5px}a{color:#a3d7ff;font-weight:bold}td:first-child small{color:#ffca71}.Confirmada td:first-child small{color:#75e3ad}table{border-collapse:collapse;width:100%;min-width:850px}div{overflow-x:auto}th,td{text-align:left;padding:14px 12px;border-bottom:1px solid #2c3545;vertical-align:top}td:nth-child(4){white-space:nowrap}td:last-child{width:32%}th{color:#ebce9d;background:#161e2d}tr:hover{background:#141f30}input,select{padding:12px;background:#131c2b;color:white;border:1px solid #38465c;border-radius:7px;font:inherit;margin:5px 12px 18px 0;max-width:100%}input{width:350px}</style>
 <h1>Pharloom · Revisão de 148 locais</h1><p>Abra o mapa pelo arquivo BAT. Digite o código na busca do mapa ou clique nele nesta lista para abrir o local na porta padrão. Se já estiver com o mapa aberto, prefira a busca para manter uma só aba.</p>
 <p>X e Y partem do canto superior esquerdo do mapa. As porcentagens partem da esquerda e da base da sala, nessa ordem. Em áreas ocultas, cada par identifica uma zona revelada. A entrada pode ficar em outro ponto.</p>
 <input id="q" type="search" placeholder="Buscar nome, região, sala ou código" aria-label="Buscar"><select id="filter" aria-label="Situação"><option value="">Todos os locais</option><option value="Aproximada">Aproximadas</option><option value="Confirmada">Confirmadas</option></select><b id="count"></b><div><table><thead><tr><th>Busca</th><th>Localização</th><th>Região e sala</th><th>X / Y no mapa</th><th>Pistas e posição na sala</th></tr></thead><tbody>"""+''.join(body)+"""</tbody></table></div>
 <script>const el=id=>document.getElementById(id);function run(){let n=0;for(const r of document.querySelectorAll('tbody tr')){r.hidden=!!el('filter').value&&r.className!==el('filter').value||!r.textContent.toLowerCase().includes(el('q').value.trim().toLowerCase());if(!r.hidden)n++}el('count').textContent=n+' de 148'}el('filter').onchange=el('q').oninput=run;run()</script></html>""",encoding='utf8')
