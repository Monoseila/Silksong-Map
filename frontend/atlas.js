import {spacing,markerSize} from './spacing.js'
import {symbol,color} from './icons.js'
const $=id=>document.getElementById(id),clamp=(v,a,b)=>Math.min(b,Math.max(a,v))
function tint(hex,t){
 const a=hex.slice(1).match(/../g).map(q=>Math.round(parseInt(q,16)*(1-t)+255*t))
 return 'rgb('+a.join(',')+')'
}
export function atlas(geo,view,hooks){
 let W,H,D,pins=[],hits=[],drag=null,frame,dirty=true,land=$('land'),el=$('pins'),ctx=el.getContext('2d'),bg=land.getContext('2d'),tip=$('tip')
 const [mw,mh]=geo.bounds,probe=document.createElement('canvas').getContext('2d')
 const surfaces=geo.surfaces.map(s=>({...s,path:new Path2D(s.shape),sections:s.sections.map(([color,p])=>[color,new Path2D(p)]),walls:s.borders.map(([color,p])=>[color,new Path2D(p)]),label:tint(s.edge,.34)}))
 const icons=new Map(),badge=$('region')
 const pairs=new Set(geo.pairs.flat())
 let visible=[],portals=[],bare=false,cursor=null,zooming=null,cache=null
 const active=sc=>geo.era[sc]===undefined||geo.era[sc]===Number(hooks.late())
 const project=(x,y)=>[(x-view.x)*view.z+W/2,(y-view.y)*view.z+H/2]
 const world=(x,y)=>[view.x+(x-W/2)/view.z,view.y+(y-H/2)/view.z]
 const within=({bounds:[u,v,w,h]},x,y)=>u-1<=x&&x<=u+w+1&&v-1<=y&&y<=v+h+1
 // Identity transform, in world units. Test in reverse painter order, including holes.
 function areaAt(x,y){
  for(let j=visible.length-1;j>=0;j--){
   const a=visible[j]
   if(within(a,x,y)&&probe.isPointInPath(a.path,x,y,'evenodd'))return a
  }
 }
 function render(c,left,top,z,w,h,layout){
  c.setTransform(1,0,0,1,0,0);c.fillStyle='#090e18';c.fillRect(0,0,w,h)
  c.setTransform(z,0,0,z,-left*z,-top*z)
  for(const id of geo.layouts[layout]){
   const a=surfaces[id],[x,y,l,t]=a.bounds
   if(x>left+w/z+1||y>top+h/z+1||x+l+1<left||y+t+1<top)continue
   c.fillStyle=a.fill;c.fill(a.path,'evenodd')
   for(const [color,path] of a.sections){c.fillStyle=color;c.fill(path,'evenodd')}
   for(const [color,path] of a.walls){c.fillStyle=color;c.fill(path,'evenodd')}
  }
  c.setTransform(1,0,0,1,0,0)
 }
 // Keep the full-terrain preview and recent close views separate. At the
 // overview the camera can move beyond the map without invalidating the image.
 const recent=[]
 let preview=null,releaseTimer=0
 const previewScale=()=>Math.min(.72*D,.96)
 function prepareTerrain(layout,scale){
  if(!preview||preview.layout!==layout||preview.scale!==scale){
   const img=preview?.img||document.createElement('canvas')
   img.width=Math.ceil(mw*scale)+4;img.height=Math.ceil(mh*scale)+4
   render(img.getContext('2d',{alpha:false}),-2/scale,-2/scale,scale,img.width,img.height,layout)
   preview={img,layout,scale}
  }
 }
 function release(keepPreview=false){
  clearTimeout(releaseTimer);releaseTimer=0
  if(!keepPreview)preview=null
  cache=null;recent.length=0
 }
 function navigate(left,top,right,bottom,z,layout){
  if(releaseTimer){clearTimeout(releaseTimer);releaseTimer=0}
  bg.setTransform(1,0,0,1,0,0)
  const scale=previewScale()
  if(z*D<=scale*1.48){
   prepareTerrain(layout,scale)
   const img=preview.img,f=z*D/scale
   if(left<0||top<0||right>mw||bottom>mh){
    bg.fillStyle='#090e18';bg.fillRect(0,0,land.width,land.height)
   }
   bg.drawImage(img,-left*z*D-2*f,-top*z*D-2*f,img.width*f,img.height*f)
   return
  }
  const fits=c=>c.layout===layout&&z<=c.scale*1.55&&z>=c.scale*.48&&
                 left>=c.left&&top>=c.top&&right<=c.right&&bottom<=c.bottom
  if(!cache||!fits(cache)){
   const i=recent.findIndex(fits)
   if(cache)recent.push(cache)
   if(i>=0)cache=recent.splice(i,1)[0]
   else{
    const w=Math.ceil(W*D*1.42),h=Math.ceil(H*D*1.42)
    // Reuse backing stores, including when changing wheel direction. Bound
    // retained overscan to two surfaces and avoid a second large HiDPI buffer.
    const max=w*h<=6000000?2:1
    const img=recent.length>=max?recent.shift().img:document.createElement('canvas')
    const s=z*(zooming?.target<z ? .82:1.1)
    if(img.width!==w)img.width=w
    if(img.height!==h)img.height=h
    const dx=w/(2*s*D),dy=h/(2*s*D)
    cache={img,scale:s,layout,left:view.x-dx,right:view.x+dx,top:view.y-dy,bottom:view.y+dy}
    render(img.getContext('2d',{alpha:false}),cache.left,cache.top,s*D,w,h,layout)
   }
  }
  const s=cache.scale*D
  bg.drawImage(cache.img,(left-cache.left)*s,(top-cache.top)*s,W*s/z,H*s/z,0,0,land.width,land.height)
 }
 function paint(){
  const z=view.z,[left,top]=world(0,0),[right,bottom]=world(W,H),layout=Number(hooks.late())
  visible=geo.layouts[layout].map(id=>surfaces[id]).filter(({bounds:[l,t,w,h]})=>l<right+1&&t<bottom+1&&l+w>left-1&&t+h>top-1)
  if(zooming||drag?.moved)navigate(left,top,right,bottom,z,layout)
  else{
   if((cache||preview&&z*D>previewScale()*1.48)&&!releaseTimer)
    releaseTimer=setTimeout(()=>release(!document.hidden&&view.z*D<=previewScale()*1.48),2500)
   render(bg,left,top,z*D,land.width,land.height,layout)
  }
  portals=[]
  bg.setTransform(D,0,0,D,0,0)
  if(z>=1.05)for(let i=0;i<geo.portals.length;i++){
   const [sc,dst,key,u,v]=geo.portals[i]
   if(!active(sc)||!active(dst)||u<left||u>right||v<top||v>bottom)continue
   const [sx,sy]=project(u,v),door=key.startsWith('door'),t=3.6
   // Edges are survey geometry. A transit relation never generates an extra line.
   if(!door&&(!bare||z<1.65))continue
   if(!door&&!areaAt(u,v))continue
   portals.push({sx,sy,sc,dst,key})
   bg.beginPath()
   if(door){bg.moveTo(sx,sy-t*1.25);bg.lineTo(sx+t,sy);bg.lineTo(sx,sy+t*1.25);bg.lineTo(sx-t,sy);bg.closePath()}
   else bg.arc(sx,sy,1.85,0,Math.PI*2)
   bg.fillStyle=door?'#ffda94':pairs.has(i)?'#d1e2ec':'#172334';bg.fill()
   bg.strokeStyle=door||pairs.has(i)?'#111827':'#adbeca';bg.lineWidth=.9;bg.stroke()
  }
 }
 let markerScale=1
 try{
  const n=Number(localStorage.getItem('pharloom.markerScale'))
  if(n>=.7&&n<=1.5)markerScale=n
 }catch{}
 let layoutCount=0
 const pinWidth=()=>markerSize(view.z,layoutCount)*markerScale
 let radius=0,layout=spacing([]),pitch=0,reference=null,respawn=null
 // The grid indexes independent screen targets. It never changes their placement.
 let cell=40
 const tipOffset=1.72
 let heads=new Int32Array(0),stride=0,rowsHigh=0
 function arrange(){
  hits.length=0
  // A tap on the tip must still reach the head in a neighbouring cell.
  cell=Math.max(40,Math.ceil(tipOffset*radius+3))
  stride=Math.ceil(W/cell)+6;rowsHigh=Math.ceil(H/cell)+6
  if(heads.length<stride*rowsHigh)heads=new Int32Array(stride*rowsHigh)
  heads.fill(-1,0,stride*rowsHigh)
  if(bare)return
  const pad=radius*1.9
  const z=view.z,left=W/2-view.x*z,top=H/2-view.y*z
  for(let i=0;i<pins.length;i++){
   const p=pins[i],ox=p.x*z+left,oy=p.y*z+top,x=ox+p.dx,y=oy+p.dy-tipOffset*radius
   if(x< -pad||y< -pad||x>W+pad||y>H+pad)continue
   const h=p.hit,key=(Math.floor(y/cell)+3)*stride+Math.floor(x/cell)+3
   h.x=x;h.y=y;h.ox=ox;h.oy=oy;h.next=heads[key]
   heads[key]=hits.length;hits.push(h)
  }
 }
 function nearLabel(x,y,w,h){
  const l=Math.max(0,Math.floor((x-w)/cell)+3),r=Math.min(stride-1,Math.floor((x+w)/cell)+3)
  const b=Math.min(rowsHigh-1,Math.floor((y+h)/cell)+3)
  for(let j=Math.max(0,Math.floor((y-h)/cell)+3);j<=b;j++){
   for(let k=j*stride+l,end=j*stride+r;k<=end;k++){
    for(let i=heads[k];i>=0;i=hits[i].next){
     const p=hits[i]
     if(Math.abs(p.x-x)<w&&Math.abs(p.y-y)<h)return true
    }
   }
  }
  return false
 }
 function sprite(m,done,level,size){
  const k=m.icon||m.cat,c=m.color||color(k)
  const img=document.createElement('canvas');img.width=img.height=120
  const ctx=img.getContext('2d')
  // The pin is 25 units wide and 34 high. Its white icon is centred
  // in the round head at (20,15), and the tip is at (20,36.5).
  ctx.setTransform(3,0,0,3,60,45)
  const rgb=[1,3,5].map(i=>parseInt(c.slice(i,i+2),16))
  const low=Math.min(...rgb)
  const fill=rgb.map(q=>Math.round(48+Math.max(0,q-low)*.66+(q-low*.5)*.28))
  ctx.beginPath()
  ctx.moveTo(0,21.5)
  ctx.bezierCurveTo(-3,18,-12.5,8.1,-12.5,0)
  ctx.arc(0,0,12.5,Math.PI,2*Math.PI)
  ctx.bezierCurveTo(12.5,8.1,3,18,0,21.5)
  ctx.closePath()
  ctx.lineJoin='round';ctx.lineWidth=1.25;ctx.strokeStyle='#0a111e';ctx.stroke()
  ctx.fillStyle=done?'#344152':k==='Locked Door'?'#4c7686':'rgb('+fill.join(',')+')'
  ctx.fill()
  ctx.save();ctx.translate(-7.8,-7.8);ctx.scale(.65,.65)
  ctx.lineWidth=size<16?2.65:2.15;ctx.lineCap='round'
  ctx.strokeStyle=ctx.fillStyle=done?'#8998ab':'#fff'
  if(k==='Locked Door'){
   ctx.beginPath();ctx.arc(12,8,4.5,Math.PI,2*Math.PI);ctx.lineTo(16.5,11);ctx.moveTo(7.5,8);ctx.lineTo(7.5,11);ctx.stroke()
   ctx.beginPath();ctx.roundRect(4,10,16,12,2);ctx.fill()
   ctx.fillStyle=done?'#344152':'#4c7686'
   ctx.beginPath();ctx.arc(12,15,1.8,0,7);ctx.fill();ctx.fillRect(11,15,2,4)
  }else{
   if(!icons.has(k))icons.set(k,new Path2D(symbol(k)))
   ctx.stroke(icons.get(k))
  }
  ctx.restore()
  if(level){
   ctx.fillStyle=level==='Confirmed'?'#75e3ad':'#ffca71';ctx.strokeStyle='#101621';ctx.lineWidth=1.5
   ctx.beginPath();ctx.arc(-8.5,-8,3.6,0,7);ctx.fill();ctx.stroke()
  }
  if(done){
   ctx.fillStyle='#78dfac';ctx.beginPath();ctx.arc(8,7,5.5,0,7);ctx.fill()
   ctx.strokeStyle='#0c241d';ctx.lineWidth=1.8;ctx.beginPath();ctx.moveTo(5,7);ctx.lineTo(7,9);ctx.lineTo(11,5);ctx.stroke()
  }

  return img
 }
 // Pack icons of each size into shared pages. Only new variants need rasterization.
 const styles=new Map(),sheets=new Map()
 function artFor(m,done,level){
  const key=[m.icon||m.cat,m.color,done,level].join('|')
  let art=styles.get(key)
  if(!art){
   art={m,done,level,tiles:[],masters:[]}
   styles.set(key,art)
  }
  return art
 }
 function tile(art,size){
  if(art.tiles[size])return art.tiles[size]
  const step=size+4,cols=Math.min(16,Math.floor(1280/step))
  let page=sheets.get(size)
  if(!page||page.used===cols*cols){
   const img=document.createElement('canvas')
   img.width=img.height=cols*step
   const g=img.getContext('2d')
   g.imageSmoothingQuality='high'
   if(page)freeze(page)
   page={img,g,size,used:0,bitmap:null,pending:false,unsupported:false}
   sheets.set(size,page)
  }
  if(page.bitmap){page.bitmap.close();page.bitmap=null}
  const n=page.used++,x=(n%cols)*step+2,y=Math.floor(n/cols)*step+2
  const variant=Number(size>=16)
  const source=art.masters[variant]??=sprite(art.m,art.done,art.level,size)
  page.g.drawImage(source,x,y,size,size)
  return art.tiles[size]={page,x,y}
 }
 const resolution=w=>w<=9?8:w<=14?12:w<=19?16:w<=28?24:w<=41?36:w<=56?52:80
 // ImageBitmap avoids repeated canvas-to-canvas transfers on dense zooms.
 // Reject snapshots if another style was added before conversion completed.
 function freeze(page){
  if(!window.createImageBitmap||page.pending||page.bitmap||page.unsupported)return
  const count=page.used
  page.pending=true
  createImageBitmap(page.img).then(bitmap=>{
   if(page.used===count)page.bitmap=bitmap
   else bitmap.close()
  }).catch(()=>{page.unsupported=true}).finally(()=>{
   page.pending=false
   if(page.used!==count&&sheets.get(page.size)===page)freeze(page)
  })
 }
 let warmTask=0
 const idle=window.requestIdleCallback?.bind(window)??(f=>setTimeout(()=>f({timeRemaining:()=>5}),20))
 const cancelIdle=window.cancelIdleCallback?.bind(window)??clearTimeout
 function warm(){
  if(warmTask)cancelIdle(warmTask)
  warmTask=0
  if(batch||!activeStyles.length||bare)return
  const sizes=[8,12,16,24,36,52,80].filter(n=>n<=resolution(37*D)||n===52)
  sizes.sort((a,b)=>Math.abs(a-radius*3.2*D)-Math.abs(b-radius*3.2*D))
  let i=0,j=0
  function prepareIcons(deadline){
   warmTask=0
   if(zooming||drag?.moved||document.hidden||bare)return
   const stop=performance.now()+Math.min(2.5,deadline.timeRemaining())
   while(i<sizes.length){
    const size=sizes[i]
    while(j<activeStyles.length){
     const art=activeStyles[j++]
     if(!art.tiles[size])tile(art,size)
     if(performance.now()>=stop){warmTask=idle(prepareIcons);return}
    }
    const page=sheets.get(size)
    if(page)freeze(page)
    i++;j=0
   }
  }
  warmTask=idle(prepareIcons)
 }
 document.addEventListener('visibilitychange',()=>{
  if(document.hidden)release()
  else warm()
 })
 function prepare(size){
  if(tileSize===size)return
  for(const art of activeStyles)art.current=tile(art,size)
  const page=sheets.get(size)
  if(page)freeze(page)
  tileSize=size
 }
 let tileSize=0,activeStyles=[]
 // One transparent GPU layer between terrain and labels. A static sheet holds
 // the icon artwork. Per frame only upload visible centres and sheet indices.
 function makeBatch(){
  const surface=document.createElement('canvas')
  const gl=surface.getContext('webgl2',{alpha:true,antialias:false,depth:false,stencil:false,failIfMajorPerformanceCaveat:true})
  if(!gl)return null
  const program=gl.createProgram()
  function shader(kind,src){
   const sh=gl.createShader(kind)
   gl.shaderSource(sh,src);gl.compileShader(sh)
   gl.attachShader(program,sh);gl.deleteShader(sh)
  }
  shader(gl.VERTEX_SHADER,`#version 300 es
    layout(location=0) in vec3 marker;
    uniform vec2 pixel;
    uniform float side,rows;
    out vec2 uv;
    void main(){
     vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1);
     gl_Position=vec4((marker.xy+(q-.5)*side)*pixel+vec2(-1.,1.),0.,1.);
     uv=(vec2(mod(marker.z,16.),floor(marker.z/16.))+(.0625+.875*q))/vec2(16.,rows);
    }`)
  shader(gl.FRAGMENT_SHADER,`#version 300 es
    precision highp float;
    uniform sampler2D atlas;
    in vec2 uv;
    out vec4 outColor;
    void main(){ outColor=texture(atlas,uv); }`)
  gl.linkProgram(program)
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))return null
  gl.useProgram(program)
  const pixel=gl.getUniformLocation(program,'pixel'),side=gl.getUniformLocation(program,'side')
  const sheet=document.createElement('canvas')
  // Larger heads need more source pixels. Start with 128 icons and
  // allocate extra rows only for additional completion/custom styles.
  sheet.width=2048;sheet.height=1024
  const sheetRows=gl.getUniformLocation(program,'rows')
  const g=sheet.getContext('2d')
  const texture=gl.createTexture()
  gl.bindTexture(gl.TEXTURE_2D,texture)
  gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR)
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAX_LEVEL,3)
  gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer())
  gl.enableVertexAttribArray(0)
  gl.vertexAttribPointer(0,3,gl.FLOAT,false,0,0)
  gl.vertexAttribDivisor(0,1)
  surface.id='markerBatch'
  surface.setAttribute('aria-hidden','true')
  surface.style.cssText='pointer-events:none;width:100%;height:100%'
  el.before(surface)
  let data=new Float32Array(0),slots=new Map(),ready=false
  surface.addEventListener('webglcontextlost',()=>{
   surface.remove();batch=null;redraw()
  })
  function update(){
   ready=activeStyles.length<=512
   if(!ready)return
   if(slots.size+activeStyles.filter(a=>!slots.has(a)).length>sheet.height/8){
    slots.clear()
    while(activeStyles.length>sheet.height/8)sheet.height*=2
    g.clearRect(0,0,sheet.width,sheet.height)
   }
   const n=slots.size
   for(const art of activeStyles){
    if(slots.has(art))continue
    const slot=slots.size
    slots.set(art,slot);art.slot=slot
    const src=art.masters[0]??=sprite(art.m,art.done,art.level,12)
    g.drawImage(src,(slot%16)*128+8,(slot>>4)*128+8,112,112)
   }
   if(n!==slots.size){
    gl.uniform1f(sheetRows,sheet.height/128)
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,sheet)
    gl.generateMipmap(gl.TEXTURE_2D)
   }
  }
  function render(w){
   if(surface.width!==el.width||surface.height!==el.height){
    surface.width=el.width;surface.height=el.height
    gl.viewport(0,0,surface.width,surface.height)
   }
   gl.clear(gl.COLOR_BUFFER_BIT)
   if(!ready||!hits.length)return ready
   if(data.length<3*hits.length){
    data=new Float32Array(3*pins.length)
    gl.bufferData(gl.ARRAY_BUFFER,data.byteLength,gl.STREAM_DRAW)
   }
   let j=0
   for(let i=0;i<hits.length;i++){
    const h=hits[i]
    data[j++]=h.x;data[j++]=h.y+w*.125;data[j++]=h.p.art.slot
   }
   gl.bufferSubData(gl.ARRAY_BUFFER,0,data,0,j)
   gl.uniform2f(pixel,2/W,-2/H);gl.uniform1f(side,w)
   gl.drawArraysInstanced(gl.TRIANGLE_STRIP,0,4,hits.length)
   return true
  }
  return {update,render}
 }
 let batch=makeBatch()
 function drawPins(w){
  if(batch?.render(w)||!hits.length)return
  const size=resolution(w*D),pad=w*.5
  prepare(size)
  for(let i=0;i<hits.length;i++){
   const h=hits[i],t=h.p.art.current
   ctx.drawImage(t.page.bitmap||t.page.img,t.x,t.y,size,size,h.x-pad,h.y-pad+w*.125,w,w)
  }
 }
 // Cache available space either side of each label as the camera moves.
 // A sample is taken only when that part of the label is inside the view.
 const ranges=[new WeakMap(),new WeakMap()]
 function labelFits(a,anchor,w,z,cache){
  const [u,v]=anchor
  const walls=z>1.25
  let pair=cache.get(anchor)
  if(!pair){pair=[];cache.set(anchor,pair)}
  const state=pair[+walls]??={free:0,block:Infinity}
  const half=w/(2*z)
  if(half>=state.block)return false
  if(half<state.free)return true
  if(!state.free&&areaAt(u,v)!==a){state.block=0;return false}
  const step=walls?1.25:4
  for(let d=state.free;d<=half;d+=step){
   for(const x of [u-d,u+d]){
    const other=areaAt(x,v)
    if(other&&other!==a||walls&&a.walls.some(([,p])=>probe.isPointInPath(p,x,v,'evenodd'))){
     state.block=d;return false
    }
   }
   state.free=d+step
  }
  return true
 }
 function names(rad){
  ctx.textAlign='center';ctx.textBaseline='middle'
  const moving=zooming||drag?.moved,cache=ranges[Number(hooks.late())]
  const labels=[],z=view.z,exact=clamp(9+z*3,9.4,16.5),size=moving?Math.round(exact*4)/4:exact
  ctx.font='600 '+size+'px Cinzel,serif';ctx.letterSpacing=z<.6?'.4px':'1px'
  for(const a of visible){
   const text=a.name.toUpperCase()
   let w=a.fontSize===size?a.textWidth:0
   for(const anchor of a.anchors){
    const [u,v]=anchor
    const [x,y]=project(u,v)
    if(y<14||y>H-48||x<9||x>W-50)continue
    if(!w){
     if(nearLabel(x,y,rad+4,rad+size*.6+4))continue
     w=ctx.measureText(text).width
     a.fontSize=size;a.textWidth=w
    }
    if(x-w/2<9||x+w/2>W-50)continue
    if(nearLabel(x,y+rad*.36,w/2+rad+4,rad*1.4+size*.6+4)||labels.some(l=>Math.abs(l.x-x)<(l.w+w)/2+8&&Math.abs(l.y-y)<size+7))continue
    if(portals.some(p=>(bare||p.key.startsWith('door'))&&Math.abs(p.sx-x)<w/2+5&&Math.abs(p.sy-y)<size*.65))continue
    if(moving){
     if(!labelFits(a,anchor,w,z,cache))continue
    }else{
     if(areaAt(u,v)!==a)continue
     let ok=true
     for(let i=-w*.5;i<=w*.5&&ok;i+=5){
      const other=areaAt(u+i/z,v)
      if(other&&other!==a)ok=false
      if(ok&&z>1.25&&a.walls.some(([,p])=>probe.isPointInPath(p,u+i/z,v,'evenodd')))ok=false
     }
     if(!ok)continue
    }
    labels.push({x,y,w})
    ctx.fillStyle=a.label;ctx.fillText(text,x,y);break
   }
  }
  ctx.letterSpacing='0px'
 }
 function draw(now){
  frame=0
  if(zooming)advance(now)
  if(dirty)paint()
  dirty=false
  ctx.setTransform(D,0,0,D,0,0);ctx.clearRect(0,0,W,H)
  const rad=radius=pinWidth()*.5
  pitch=layout(view.z,rad*2)
  arrange();names(rad)
  drawPins(rad*3.2)
  if(respawn&&!bare){
   const [x,y]=project(...respawn)
   ctx.save();ctx.translate(x,y)
   ctx.lineWidth=2;ctx.strokeStyle='#71f8ee';ctx.beginPath();ctx.arc(0,0,21,0,Math.PI*2);ctx.stroke()
   ctx.font='600 12px Segoe UI';ctx.textAlign='center';ctx.fillStyle='#11212b';ctx.fillRect(-56,-46,112,20)
   ctx.fillStyle='#91fff2';ctx.fillText('Saved respawn',0,-36);ctx.restore()
  }
  if(reference&&!bare){
   const [x,y]=project(...reference)
   ctx.save();ctx.beginPath();ctx.arc(x,y,19,0,Math.PI*2)
   ctx.lineWidth=2;ctx.strokeStyle='#ffcf79';ctx.setLineDash([5,4]);ctx.stroke()
   ctx.restore()
  }
  if(!zooming&&!drag?.moved)warm()
  lastTip=null;hover()
 }
 function redraw(map=false){dirty||=map;if(!frame)frame=requestAnimationFrame(draw)}
 const minZ=()=>Math.min(.32,W/mw*.85,H/mh*.85)
 function setView(x,y,z){
  Object.assign(view,{x:clamp(x,0,mw),y:clamp(y,0,mh),z:clamp(z,minZ(),17)})
  dirty=true
 }
 function move(x,y,z){reference=null;zooming=null;setView(x,y,z);hooks.close();hideTip();redraw(true);hooks.save()}
 function zoom(f,x=W/2,y=H/2){
  const target=clamp((zooming?.target??view.z)*f,minZ(),17)
  if(target===view.z&&!zooming)return
  const [u,v]=world(x,y)
  zooming={u,v,x,y,target,last:zooming?.last??performance.now()-5}
  hooks.close();hideTip();redraw()
 }
 function advance(now){
  const a=zooming,dt=clamp(now-a.last,1,48)
  a.last=now
  let gap=Math.log(a.target/view.z)*Math.exp(-dt/49)
  if(Math.abs(gap)<.00055)gap=0
  const z=a.target*Math.exp(-gap)
  setView(a.u-(a.x-W/2)/z,a.v-(a.y-H/2)/z,z)
  if(drag&&cursor){drag.x=cursor[0];drag.y=cursor[1];drag.u=view.x;drag.v=view.y}
  if(gap)redraw(true)
  else{zooming=null;hooks.save()}
 }
 function size(){
  const w=$('map').clientWidth,h=$('map').clientHeight,d=Math.min(2,devicePixelRatio)
  if(W===w&&H===h&&D===d)return
  W=w;H=h;D=d
  for(const c of [land,el]){c.width=Math.round(W*D);c.height=Math.round(H*D);c.style.width=W+'px';c.style.height=H+'px'}
  release();zooming=null;drag=null;clearCursor();hooks.close();redraw(true)
 }
 window.addEventListener('blur',()=>{drag=null;clearCursor();redraw(true)})
 function hit(x,y){
  if(!hits.length)return
  const key=(Math.floor(y/cell)+3)*stride+Math.floor(x/cell)+3
  // Pick the frontmost painted pin. The tapered half narrows to the tip.
  let best,front=-1,margin=Infinity
  for(let r=key-stride;r<=key+stride;r+=stride){
   for(let k=r-1;k<=r+1;k++)for(let i=heads[k];i>=0;i=hits[i].next){
    if(i<=front)continue
    const h=hits[i],dx=Math.abs(h.x-x),dy=y-h.y
    if(dy< -radius-2||dy>tipOffset*radius+2||dx>radius+2)continue
    const t=Math.max(0,dy/(tipOffset*radius))
    const half=dy<=0?Math.sqrt(Math.max(0,radius*radius-dy*dy)):radius*(1-t**1.68)
    const gap=Math.max(dx-half,-radius-dy,dy-tipOffset*radius)
    if(gap<=0){best=h;front=i}
    else if(front<0&&gap<=2&&gap<margin){best=h;margin=gap}
   }
  }
  return best
 }
 const relative=e=>{const r=el.getBoundingClientRect();return [(e.clientX-r.left)*W/r.width,(e.clientY-r.top)*H/r.height]}
 const line=$('leader'),stem=line.firstElementChild,dot=line.lastElementChild
 const thumb=document.createElement('canvas')
 thumb.width=thumb.height=60
 thumb.style.cssText='position:static;width:30px;height:30px;vertical-align:middle'
 const thumbCtx=thumb.getContext('2d')
 let hoverFrame=0,lastTip=null,tipW=0,tipH=0
 function scheduleHover(){
  if(!frame&&!hoverFrame)hoverFrame=requestAnimationFrame(()=>{hoverFrame=0;if(!frame)hover()})
 }
 function hideTip(){
  if(!tip.hidden)tip.hidden=true
  if(line.style.display!=='none')line.style.display='none'
  lastTip=null
 }
 function clearCursor(){cursor=null;hideTip();badge.textContent='—';badge.style.color=''}
 function hover(){
  if(!cursor)return
  const [x,y]=cursor,a=areaAt(...world(x,y))
  const label=a?.name||'—'
  if(badge.textContent!==label){badge.textContent=label;badge.style.color=a?.label||''}
  if(zooming||drag?.moved||hooks.placing()){if(hooks.placing())el.style.cursor='crosshair';hideTip();return}
  const h=hit(x,y)
  el.style.cursor=h?'pointer':'grab'
  let portal,nearest=49
  if(!h)for(const p of portals){const dist=(x-p.sx)**2+(y-p.sy)**2;if(dist<nearest){nearest=dist;portal=p}}
  const target=h||portal
  if(!target){hideTip();return}
  if(target!==lastTip){
   lastTip=target
   if(h&&h.p.dx**2+h.p.dy**2>1){
    stem.setAttribute('x1',h.x);stem.setAttribute('y1',h.y+tipOffset*radius)
    stem.setAttribute('x2',h.ox);stem.setAttribute('y2',h.oy)
    dot.setAttribute('cx',h.ox);dot.setAttribute('cy',h.oy)
    line.style.display='block'
   }else line.style.display='none'
   tip.textContent=h?[h.p.m.name,h.p.m.cat,h.p.m.confidence?.[h.p.n]].filter(Boolean).join(' · '):(geo.zones[portal.sc]||portal.sc)+' → '+(geo.zones[portal.dst]||portal.dst)+' · '+portal.dst+' / '+portal.key
   if(h&&radius<11){
    thumbCtx.clearRect(0,0,60,60)
    const t=tile(h.p.art,52)
    thumbCtx.drawImage(t.page.bitmap||t.page.img,t.x,t.y,52,52,0,0,60,60)
    tip.prepend(thumb)
   }
   tip.hidden=false
   tipW=tip.offsetWidth;tipH=tip.offsetHeight
  }
  tip.style.transform='translate3d('+clamp(x+16,4,W-tipW-5)+'px,'+Math.max(4,y-tipH-10)+'px,0)'
 }
 new ResizeObserver(size).observe($('map'));size();document.fonts.ready.then(()=>{for(const a of surfaces)a.fontSize=0;redraw()})
 el.onwheel=e=>{
  e.preventDefault();cursor=relative(e)
  zoom(Math.exp(-clamp(e.deltaY*(e.deltaMode===1?20:e.deltaMode===2?H:1),-200,200)*.0022),...cursor)
 }
 el.onpointerdown=e=>{
  if(e.button!==0)return
  el.setPointerCapture(e.pointerId);hideTip()
  cursor=relative(e)
  const [x,y]=cursor
  drag={x,y,u:view.x,v:view.y}
 }
 el.onpointermove=e=>{
  let [x,y]=relative(e)
  if(x<0||y<0||x>=W||y>=H)clearCursor()
  else cursor=[x,y]
  if(drag){
   const dx=x-drag.x,dy=y-drag.y
   if(drag.moved||Math.hypot(dx,dy)>4){
    if(zooming){zooming.x+=dx;zooming.y+=dy;drag.x=x;drag.y=y;drag.u=view.x;drag.v=view.y}
    drag.moved=true;el.style.cursor='grabbing'
    setView(drag.u-dx/view.z,drag.v-dy/view.z,view.z)
    if(zooming){drag.u=view.x;drag.v=view.y}
    hooks.close();redraw(true);hooks.save()
   }
  }else{
   scheduleHover()
  }
 }
 el.onpointerleave=clearCursor
 el.onpointercancel=()=>{drag=null;clearCursor();redraw(true)}
 el.onpointerup=e=>{
  if(!drag||e.button!==0)return
  const was=drag;drag=null;if(reference&&!was.moved){reference=null;redraw()};el.style.cursor='grab'
  if(was.moved){redraw(true);return}
  const [x,y]=relative(e),h=hit(x,y);hideTip()
  if(hooks.placing())hooks.place(world(x,y))
  else if(h)hooks.open(h.p,h.x,h.y)
  else hooks.close()
 }
 el.oncontextmenu=e=>{
  const h=hit(...relative(e));if(!h)return
  e.preventDefault();hideTip()
  hooks.toggle(h.p.m)
 }
 $('plus').onclick=()=>zoom(1.45);$('minus').onclick=()=>zoom(1/1.45)
 $('fit').onclick=()=>move(mw/2,mh/2,Math.min(W/mw,H/mh)*.94)
 $('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
 $('layers').onclick=()=>{
  bare=!bare;hideTip();hooks.close()
  $('layers').classList.toggle('selected',bare)
  $('layers').setAttribute('aria-pressed',String(bare))
  $('layers').title=bare?'Restore marker layer':'Inspect geography without markers'
  redraw(true)
 }
 // Keep a few layouts for quick mode changes. In near-full views the few
 // hidden items reserve their space to prevent all their neighbours jumping.
 const layouts=[]
 function geometry(rows){
  const index=layouts.findIndex(entry=>entry.rows.length===rows.length&&entry.rows.every((m,i)=>m===rows[i])&&
   entry.custom.every(p=>p.x===p.m.pos[p.n][0]&&p.y===p.m.pos[p.n][1]))
  if(index>=0){
   const selected=layouts.splice(index,1)[0]
   layouts.unshift(selected)
   return selected
  }
  const sites=[]
  for(const m of rows)m.pos.forEach((pt,n)=>{
   const [x,y]=m.display?.[n]?.point||pt
   const p={m,n,x,y,dx:0,dy:0,art:null}
   p.hit={x:0,y:0,ox:0,oy:0,p,next:-1}
   sites.push(p)
  })
  sites.sort((a,b)=>a.m.id<b.m.id?-1:a.m.id>b.m.id?1:a.n-b.n)
  const entry={rows:rows.slice(),sites:sites.slice().sort((a,b)=>a.y-b.y),layout:spacing(sites,hooks.seed),custom:sites.filter(p=>p.m.custom)}
  layouts.unshift(entry)
  if(layouts.length>4)layouts.pop()
  return entry
 }
 function set(rows,all=rows){
  const broad=all.length>=800&&rows.length>=.85*all.length
  const bank=geometry(broad?all:rows)
  const visible=broad&&rows.length!==all.length?new Set(rows):null
  const next=visible?bank.sites.filter(p=>visible.has(p.m)):bank.sites
  let changed=next.length!==pins.length||next.some((p,i)=>pins[i]!==p)
  pins=next;layout=bank.layout;layoutCount=bank.sites.length
  if(styles.size>384){
   for(const page of sheets.values())page.bitmap?.close()
   styles.clear();sheets.clear()
   for(const entry of layouts)for(const p of entry.sites)p.art=null
   changed=true
  }
  const types=new Set()
  for(const p of pins){
   const m=p.m,done=!!hooks.found(m)
   if(!p.art||p.art.done!==done||m.custom){
    p.art=artFor(m,done,m.confidence?.[p.n])
    changed=true
   }
   types.add(p.art)
  }
  if(changed){
   tileSize=0;activeStyles=[...types];batch?.update()
   redraw()
  }
 }
 return {respawn(p){respawn=p;redraw()},get markerScale(){return markerScale},scalePins(n){
  markerScale=clamp(n,.7,1.5);redraw()
  try{localStorage.setItem('pharloom.markerScale',markerScale)}catch{}
 },reference(x,y){move(x,y,Math.max(5,view.z));reference=[x,y]},repaint:()=>{release();redraw(true)},restore(){if(bare)$('layers').click()},set,focus(m,n=0){
  if(bare)$('layers').click()
  move(...(m.display?.[n]?.point||m.pos[n]),Math.max(3.35,view.z))
  const width=pinWidth()
  layout(view.z,width)
  const p=pins.find(q=>q.m===m&&q.n===n)
  hooks.open({m,n},W/2+(p?.dx||0),H/2+(p?.dy||0)-tipOffset*width/2)
 },redraw,move}
}
