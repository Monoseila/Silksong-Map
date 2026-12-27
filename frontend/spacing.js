// CSS head width increases as the view widens. Give small selections more room.
export function markerSize(z,n){
 const boost=1/(1+n/430)
 return 2*(11.1+4.9/(1+z*1.6))*(1+boost*.9)
}
// All layouts live in map space. No camera centre, clipping or frame history enters this calculation.
export function spacing(pins,seed,build=false){
 // Fit the head and the longer tail by solving in height-normalized coordinates.
 const aspect=1.31
 const N=pins.length,L=2*N
 const base=new Float64Array(L),order=new Map()
 const head=new Int32Array(32768),next=new Int32Array(N),key=(x,y)=>(Math.imul(x,73856093)^Math.imul(y,19349663))&32767
 for(let i=0;i<N;i++){
  const p=pins[i],k=p.x+','+p.y,j=order.get(k)||0
  order.set(k,j+1)
  base[i*2]=p.x;base[i*2+1]=p.y/aspect
  p.rank=j
 }
 // Optional cache for the canonical list. Any coordinate or count mismatch
 // (including custom pins) falls back to the very same deterministic solver.
 const touched=new Uint8Array(head.length)
 const fine=N>=3400,count=35,steps=[]
 // Match every non-personal coordinate before accepting a partial seed.
 let customBase=null
 if(fine&&seed&&seed[0]===3&&N>seed[1]&&seed.length===2+2*seed[1]*(count+1)){
  const ids=new Int32Array(N)
  let j=0
  for(let i=0;i<N;i++){
   if(pins[i].m?.custom){ids[i]=-1;continue}
   if(base[2*i]!==seed[2+j]||base[2*i+1]!==seed[3+j]){j=-1;break}
   ids[i]=j;j+=2
  }
  if(j===2*seed[1]&&seed.every(Number.isFinite))customBase=ids
 }
 // More samples where collisions are concentrated.
 const exponent=i=>!fine||i<=16?i/4:4+(i-16)/16
 // Once a neighbourhood has settled, its distance tests are redundant.
 // Keep inserting every point in the same order so a nearby move can wake it
 // immediately and the solver preserves the reference collision order.
 function wake(x,y,until){
  const a=Math.floor(x),b=Math.floor(y)
  for(let u=a-1;u<=a+1;u++)for(let v=b-1;v<=b+1;v++)touched[key(u,v)]=until
 }
 function relax(xy,limit,dist){
  const sparse=limit<=14
  if(sparse)touched.fill(0)
  for(let turn=0;turn<limit;turn++){
   head.fill(-1)
   let max=0
   for(let i=0;i<L;i+=2){
    let x=xy[i],y=xy[i+1]
    const a=Math.floor(x),b=Math.floor(y)
    let bucket=key(a,b),changed=false
    if(!sparse||touched[bucket]>=turn)for(let u=a-1;u<=a+1;u++)for(let v=b-1;v<=b+1;v++){
     for(let j=head[key(u,v)];j>=0;j=next[j>>1]){
      let dx=x-xy[j],dy=y-xy[j+1],d=Math.max(Math.abs(dx),Math.abs(dy))
      if(d>=dist)continue
      if(d<1e-14){dx=.00001;dy=0;d=.00001}
      max=Math.max(max,dist-d)
      if(Math.abs(dx)>Math.abs(dy))dy=0;else dx=0
      const f=(dist-d)*.54/d
      x+=dx*f;y+=dy*f;xy[j]-=dx*f;xy[j+1]-=dy*f
      changed=true
      if(sparse)wake(xy[j],xy[j+1],turn+1)
     }
    }
    if(changed){
     xy[i]=x;xy[i+1]=y
     bucket=key(Math.floor(x),Math.floor(y))
     if(sparse)wake(x,y,turn+1)
    }
    next[i>>1]=head[bucket];head[bucket]=i
   }
   if(max<.003)break
  }
 }
 // Cache the final displacements (in pitch units) at fixed zoom steps. The
 // canonical set is solved offline. Filtered sets fill these lazily.
 function step(index){
  if(steps[index])return steps[index]
  if(customBase&&index<count){
   const xy=new Float64Array(L),start=2+(index+1)*2*seed[1],f=2**(-exponent(index))
   for(let i=0;i<N;i++){
    const j=customBase[i]
    xy[i*2]=base[i*2]*f+(j<0?0:seed[start+j])
    xy[i*2+1]=base[i*2+1]*f+(j<0?0:seed[start+j+1])
   }
   relax(xy,8,.96)
   for(let k=0;k<L;k++)xy[k]-=base[k]*f
   return steps[index]=xy
  }
  const prev=index?step(index-1):null,xy=new Float64Array(L),f=2**(-exponent(index)),shrink=!fine||index<=16?.86:.96
  for(let k=0;k<L;k+=2){
   const j=pins[k>>1].rank,a=j*2.39996323,r=Math.sqrt(j)*.64
   xy[k]=base[k]*f+(prev?prev[k]*shrink:r*Math.cos(a))
   xy[k+1]=base[k+1]*f+(prev?prev[k+1]*shrink:r*Math.sin(a))
  }
  relax(xy,fine&&index>=16?110:20,1)
  for(let k=0;k<L;k++)xy[k]-=base[k]*f
  steps[index]=xy
  return xy
 }
 if(build){
  const table=new Float64Array(2+L*(1+count))
  table[0]=3;table[1]=N;table.set(base,2)
  for(let i=0;i<count;i++)table.set(step(i),2+(i+1)*L)
  return table
 }
 if(seed?.length===2+L*(1+count)&&seed[0]===3&&seed[1]===N&&
    base.every((x,i)=>seed[i+2]===x)&&seed.every(Number.isFinite)){
  for(let i=0;i<count;i++)steps[i]=seed.subarray(2+(i+1)*L,2+(i+2)*L)
 }
 // Test the complete pin bounds in a world-aligned grid. Interpolation
 // handles the main motion. Only residual conflicts need a free slot.
 const placed=new Float64Array(L)
 function separate(z,width){
  const w=width*1.09+1,h=width*1.42+1
  head.fill(-1)
  function clear(x,y){
   const a=Math.floor(x),b=Math.floor(y)
   for(let u=a-1;u<=a+1;u++)for(let v=b-1;v<=b+1;v++){
    for(let j=head[key(u,v)];j>=0;j=next[j]){
     if(Math.abs(placed[2*j]-x)<.99999&&Math.abs(placed[2*j+1]-y)<.99999)return false
    }
   }
   return true
  }
  for(let i=0;i<N;i++){
   const p=pins[i],x=(p.x*z+p.dx)/w,y=(p.y*z+p.dy)/h
   let px=x,py=y
   if(!clear(px,py)){
    // Expand around the interpolated position, never around the viewport.
    // A deterministic search keeps shared sites stable during a pan.
    // Try small nudges first. For packed areas visit whole grid cells
    // in expanding rings, without repeatedly testing fractional rotations.
    search:for(let r=1;;r++){
     const d=r<=4?r*.2:r-4
     if(clear(x+d,y)){px=x+d;break}
     if(clear(x-d,y)){px=x-d;break}
     if(clear(x,y+d)){py=y+d;break}
     if(clear(x,y-d)){py=y-d;break}
     const step=d<1?d:1
     for(let a=step;a<=d;a+=step){
      for(let b=-1;b<=1;b+=2){
       if(clear(x+b*a,y-d)){px=x+b*a;py=y-d;break search}
       if(clear(x+b*a,y+d)){px=x+b*a;py=y+d;break search}
       if(a===d)continue
       if(clear(x-d,y+b*a)){px=x-d;py=y+b*a;break search}
       if(clear(x+d,y+b*a)){px=x+d;py=y+b*a;break search}
      }
     }
    }
    p.dx+=(px-x)*w;p.dy+=(py-y)*h
   }
   placed[i*2]=px;placed[i*2+1]=py
   const b=key(Math.floor(px),Math.floor(py))
   next[i]=head[b];head[b]=i
  }
 }
 let last=0,lastWidth=0
 return (z,width=markerSize(z,N))=>{
  // Slider settings above 100% need a proportionally closer view before
  // forcing all pins apart, otherwise dense stacks jump across rooms.
  const zoom=z/Math.max(1,width/markerSize(z,N))
  const pitch=Math.min(width*1.18+1.5,z*20)
  if(last===z&&lastWidth===width)return pitch
  last=z;lastWidth=width
  // At a distance the point is exactly at the source, including shared sites.
  const t0=Math.max(0,Math.min(1,(zoom-.5)/1.65)),spread=t0*t0*(3-2*t0)
  if(!spread){
   for(const p of pins)p.dx=p.dy=0
   return pitch
  }
  const e=Math.max(0,Math.log2(pitch/z)),index=!fine||e<=4?4*e:16+(e-4)*16,i=Math.floor(index),t=index-i
  const a=step(i),b=t?step(i+1):a,u=pitch*(1-t),v=pitch*t
  for(let k=0;k<N;k++){
   const p=pins[k],j=k*2
   p.dx=u*a[j]+v*b[j];p.dy=aspect*(u*a[j+1]+v*b[j+1])
  }
  // Let the reserved space grow with the transition. Don't solve for
  // full screen-sized icons while the overview intentionally overlaps.
  if(zoom>1.5){
   const t=Math.min(1,(zoom-1.5)/.65)
   separate(z,width*(.68+.32*t))
  }
  if(spread<1)for(const p of pins){p.dx*=spread;p.dy*=spread}
  return pitch
 }
}


