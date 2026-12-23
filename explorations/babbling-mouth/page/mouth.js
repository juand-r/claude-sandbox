// Draws the head, cut down the middle, from the same geometry that the physics uses.
const TAU=Math.PI*2;
// head coordinates (cm, adult) -> pixels; throat, mouth and height scale with the anatomy
// (the throat shortens at the back only: jaw and chin keep the proportions of the mouth)
function headMap(an,box){ const blend=x=>{ const t=Math.min(1,Math.max(0,(x+2.1)/3.2)); return t*t*(3-2*t); };
  return (x,y)=>[box.x+box.s*(x>0?x*an.oral:x*an.depth), box.y-box.s*(y>0?y*an.depth:y*(an.pharynx+(an.depth-an.pharynx)*blend(x)))]; }
function drawHead(g,geo,an,box,col,opt={}){
  const P=geo.pose, c=geo.cuts, S=box.s, ph=an.pharynx, or=an.oral, dp=an.depth;
  const ape=!!an.muzzle, px=headMap(an,box), low_=dp/ph;                                                        // low_: undoes the shortening for parts that keep their size
  const poly=(pts,close=true)=>{ g.beginPath(); pts.forEach((p,i)=>{ const q=px(p[0],p[1]); i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]); }); if(close) g.closePath(); };
  const smooth=(pts,close=true)=>{ const q=pts.map(p=>px(p[0],p[1])), n=q.length; g.beginPath();
    if(close){ const m=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2]; let s=m(q[n-1],q[0]); g.moveTo(s[0],s[1]); for(let i=0;i<n;i++){ const e=m(q[i],q[(i+1)%n]); g.quadraticCurveTo(q[i][0],q[i][1],e[0],e[1]); } g.closePath(); }
    else { g.moveTo(q[0][0],q[0][1]); for(let i=1;i<n-1;i++){ const e=[(q[i][0]+q[i+1][0])/2,(q[i][1]+q[i+1][1])/2]; g.quadraticCurveTo(q[i][0],q[i][1],e[0],e[1]); } g.lineTo(q[n-1][0],q[n-1][1]); } };
  const fill=k=>{ g.fillStyle=k; g.fill(); }, stroke=(k,w)=>{ g.strokeStyle=k; g.lineWidth=w*S; g.lineJoin=g.lineCap='round'; g.stroke(); };
  const TX=-5,TY=4.2, cj=Math.cos(P.jaw), sj=Math.sin(P.jaw), jaw=(x,y)=>[TX+cj*(x-TX)+sj*(y-TY), TY-sj*(x-TX)+cj*(y-TY)];
  const L=P.larynx, pro=Math.max(P.pro,0), tuck=Math.max(-P.pro,0);
  const circ=(x,y,r,a=0,b=TAU,n=36)=>Array.from({length:n+1},(_,i)=>{ const t=a+(b-a)*i/n; return [x+r*Math.cos(t),y+r*Math.sin(t)]; });
  // --- lips
  const lipUp=0.22+0.30*Math.max(P.lip,0)-0.1*tuck, lipLo=lipUp-Math.max(P.lip,-0.06), xl=5.35+0.85*pro;
  // --- outside of the head
  const chin=[jaw(5.55,-1.75),jaw(5.55,-2.5),jaw(5.95,-3.3),jaw(5.5,-4.35),jaw(4.2,-4.9),jaw(2.4,-5.0)];
  const low=-13/Math.min(1,ph)-6, neck=ape?[[1.6,low],[1.2,-9.4],[1.1,-7.9],[1.3,-6.6],[1.7,-5.6]]:[[0.9,low],[0.75,-9.4],[1.15,-7.9+L],[0.9,-6.7],[1.3,-5.7]];
  const nose=ape?[[xl+0.42,lipUp+0.34],[xl+0.5,lipUp+1.05],[xl+0.1,lipUp+1.75],[5.35,2.75],[5.1,3.25],[4.6,3.55],[3.9,4.3],[3.1,5.3],[2.75,6.1],[3.35,6.7],[3.2,7.3],[1.9,7.9],[-0.5,8.8],[-3.5,9.4]]
    :[[xl+0.32,lipUp+0.24],[xl+0.22,lipUp+0.72],[5.75+0.3*pro,1.75],[5.95,2.35],[6.55,2.35],[7.35,2.75],[7.55,3.35],[7.1,4.3],[6.4,5.9],[6.05,7.1],[6.25,8.2],[6.6,9.5]];
  const face=[...(ape?[[-8.5,8.6],[-11,5.5],[-10.8,1]]:[[-10.5,9.5]]),[-10.5,low],...neck,...chin.slice().reverse(),
    [xl-0.35-0.25*tuck,lipLo-1.05],[xl+0.25-0.45*tuck,lipLo-0.62],[xl+0.28-0.6*tuck,lipLo-0.2],[xl-0.05-0.7*tuck,lipLo-0.01],
    [xl-0.55,lipLo-0.02],[xl-0.55,lipUp+0.02],[xl-0.02,lipUp+0.02],...nose];
  smooth(face); fill(col.skin);
  if(opt.outline) stroke(col.edge,0.05);
  // --- deeper tissue
  smooth([...(ape?[[-7.6,7.6],[-9.6,4.8],[-9.2,1]]:[[-9,9.5]]),[-9,low],...(ape?[[0.5,low],[0.2,-9.2],[0.2,-7],[0.8,-5.4]]:[[-0.2,low],[-0.25,-9.2],[-0.1,-7],[0.4,-5.5]]),jaw(2.2,-4.2),jaw(4.4,-4.0),jaw(5.0,-2.9),jaw(4.75,-1.2),[4.95,0.2],[5.1,1.6],
    ...(ape?[[4.9,2.5],[4.3,3.3],[3.4,4.3],[2.4,5.4],[2.0,6.3],[1.0,7.1],[-2,8.0],[-4.5,8.4]]:[[5.2,2.6],[6.4,3.1],[6.1,4.4],[5.5,6.4],[5.4,9.5]])]); fill(col.flesh);
  // spine
  for(let i=0;i<(ape?16:Math.ceil(6/Math.min(1,ph))+1);i++){ const y=3.1-2.45*i, k=q=>q>0?q:q*low_; smooth([[-6.6,k(y+0.95)],[-4.75,k(y+0.9)],[-4.65,k(y)],[-4.75,k(y-0.9)],[-6.6,k(y-0.95)],[-6.75,k(y)]]); fill(col.bone2); }
  // --- nose
  const vy=P.port>0.001?1:0, hang=P.drop;
  if(ape) smooth([[-3.35,1.9],[-3.4,3.5],[-2.6,4.4],[-0.9,4.75],[1.2,5.0],[2.7,4.8],[4.0,3.95],[4.85,3.3],[5.15,3.05],[4.7,2.95],[4.0,3.4],[3.0,3.65],[2.0,3.72],[0.2,3.75],[-0.9,3.55],[-2.0,3.1-hang*0.5]]);
  else smooth([[-3.35,1.9],[-3.4,3.6],[-2.6,4.7],[-0.9,5.2],[1.5,6.3],[4.0,6.3],[5.6,4.9],[6.6,3.3],[6.75,2.62],[6.05,2.55],[5.5,3.1],[4.3,3.55],[2.0,3.72],[0.2,3.75],[-0.9,3.55],[-2.0,3.1-hang*0.5]]); fill(col.air);
  // turbinates
  for(const t of ape?[[[0.0,4.3],[1.5,4.5],[2.9,4.25],[3.0,4.0],[1.5,4.1],[0.1,4.0]]]:[[[0.2,4.35],[2.2,4.75],[4.4,4.35],[4.6,4.0],[2.2,4.15],[0.3,4.02]],[[0.6,5.25],[2.2,5.75],[3.9,5.45],[3.9,5.1],[2.2,5.2],[0.7,4.95]]]){ smooth(t); fill(col.flesh); }
  // --- air in throat and mouth, from the cuts that the physics uses
  const out=[],inn=[]; for(let i=0;i<114;i++){ out.push([c[4*i],c[4*i+1]]); inn.push([c[4*i+2],c[4*i+3]]); }
  const gx=-2.2, gy=-7.2; // the folds
  const front=[4.68,Math.min(lipUp+0.3,0.8)], lowin=[Math.max(4.68,P.lix+0.2),lipLo-0.35];
  const airway=[[gx-0.32,gy+0.05+L],...out.filter((_,i)=>i>=9&&i<111).map(p=>p[1]<-4?[p[0],p[1]+L*(-4-p[1])/3.2]:p),[4.62,0.0],[xl-0.5,lipUp],[xl-0.5,Math.min(lipLo,lipUp)],[4.66,Math.min(P.liy-0.35,lipLo)],
    ...inn.filter((_,i)=>i>=12&&i<111).map((p,i)=>{ const o=out[i+12]; return p[1]<-4?[p[0],p[1]+L*(-4-p[1])/3.2]:p; }).reverse(),[gx+0.32,gy+0.05+L]];
  poly(airway); fill(col.air);
  // the lips themselves, and the dark of the mouth fading into the open between them
  if(lipUp-lipLo>0.02){ const a=px(xl-0.52,0)[0], b=px(xl+0.12,0)[0], f=g.createLinearGradient(a,0,b,0); f.addColorStop(0,col.air); f.addColorStop(1,col.air+'00'); poly([[xl-0.52,lipUp+0.03],[xl+0.12,lipUp+0.03],[xl+0.12,lipLo-0.03],[xl-0.52,lipLo-0.03]]); fill(f); }
  smooth([[xl-0.62,lipUp+0.12],[xl-0.42,lipUp-0.02],[xl+0.0,lipUp-0.02],[xl+0.32,lipUp+0.2],[xl+0.27,lipUp+0.52],[xl+0.02,lipUp+0.74],[xl-0.42,lipUp+0.62]]); fill(col.lip||col.bone2);
  smooth([[xl-0.62-0.6*tuck,lipLo-0.12],[xl-0.42-0.7*tuck,lipLo+0.01],[xl-0.05-0.7*tuck,lipLo+0.01],[xl+0.29-0.6*tuck,lipLo-0.2],[xl+0.24-0.45*tuck,lipLo-0.55],[xl-0.05-0.4*tuck,lipLo-0.78],[xl-0.45-0.4*tuck,lipLo-0.62]]); fill(col.lip||col.bone2);
  if(opt.pressure){ // colour every cell by its air pressure
    const p=opt.pressure; for(let k=3;k<38;k++){ const a=3*k,b=Math.min(3*k+3,113), v=Math.max(-1,Math.min(1,p[k]*opt.gain)); if(Math.abs(v)<0.03) continue;
      const q=[out[a],out[b],inn[b],inn[a]].map(r=>r[1]<-4?[r[0],r[1]+L*(-4-r[1])/3.2]:r); poly(q); g.globalAlpha=Math.min(1,Math.abs(v)); fill(v>0?col.high:col.low); g.globalAlpha=1; } }
  // windpipe
  poly([[gx-0.75,gy-0.55+L],[gx-0.8,low],[gx+0.8,low],[gx+0.75,gy-0.55+L],[gx+0.3,gy-0.12+L],[gx-0.3,gy-0.12+L]]); fill(col.air);
  // --- tongue: body, root, tip and the muscle that ties them to the jaw
  const hull=(x1,y1,r1,x2,y2,r2)=>{ const a=circ(x1,y1,r1), b=circ(x2,y2,r2), all=[...a,...b].sort((p,q)=>p[0]-q[0]||p[1]-q[1]), cr=(o,p,q)=>(p[0]-o[0])*(q[1]-o[1])-(p[1]-o[1])*(q[0]-o[0]); const half=l=>{ const h=[]; for(const p of l){ while(h.length>1&&cr(h[h.length-2],h[h.length-1],p)<=0) h.pop(); h.push(p); } h.pop(); return h; }; return [...half(all),...half(all.slice().reverse())]; };
  // the muscle under the tongue: one curve from the tip, along the floor of the mouth, to the root
  { const q=(x,y)=>px(x,y), A=q(P.tx+P.rt*.55,P.ty-P.rt*.2), F1=jaw(4.0,-2.0), F2=jaw(3.2,-3.5), F3=jaw(1.0,-4.35), R0=[P.rx-P.rr*.86,P.ry-P.rr*.55];
    g.beginPath(); g.moveTo(...q(P.bx,P.by)); g.lineTo(...A); g.bezierCurveTo(...q(P.tx+.42,P.ty-.9),...q(F1[0]+.1,F1[1]+.5),...q(...F1)); g.bezierCurveTo(...q(F1[0]-.05,F1[1]-.7),...q(F2[0]+.7,F2[1]-.1),...q(...F2));
    g.bezierCurveTo(...q(F2[0]-.8,F2[1]-.5),...q(F3[0]+.7,F3[1]-.05),...q(...F3)); g.bezierCurveTo(...q(F3[0]-.9,F3[1]+.05),...q(R0[0]+.1,R0[1]-1.1),...q(...R0)); g.closePath(); fill(col.tongue); }
  poly(hull(P.bx,P.by,P.rb,P.rx,P.ry,P.rr)); fill(col.tongue); poly(hull(P.bx,P.by,P.rb,P.tx,P.ty,P.rt)); fill(col.tongue);
  // light edge along the surface
  const surf=inn.filter((p,i)=>i>=34&&p[0]<=P.tx+0.1); if(surf.length>3){ smooth(surf,false); stroke(col.tongueLight,0.12); }
  // --- jaw bone and teeth
  smooth([jaw(4.05,-0.95),jaw(4.65,-0.9),jaw(5.05,-2.2),jaw(4.9,-3.4),jaw(4.2,-3.7),jaw(3.85,-2.6)]); fill(col.bone);
  smooth([jaw(4.22,0.06),jaw(4.5,0.06),jaw(4.72,-1.0),jaw(4.45,-1.35),jaw(4.1,-1.0)]); fill(col.tooth);
  smooth([[4.42,1.55],[4.78,1.25],[4.72,0.4],[4.6,-0.1],[4.46,-0.1],[4.36,0.5],[4.2,1.05]]); fill(col.tooth);
  // --- hard palate and soft palate
  smooth([[-0.45,3.45],[1.6,3.5],[3.6,3.15],[4.4,2.7],[4.75,1.75],[4.4,1.0],[3.95,1.22],[3.5,1.72],[3.0,2.2],[2.3,2.63],[1.5,2.92],[0.6,3.02],[-0.35,2.98]]); fill(col.bone);
  const h=hang; smooth([[-0.2,2.95],[-0.25,3.42],[-1.3,3.35-0.15*h],[-2.3,2.95-0.9*h],[-2.95+0.35*h,2.3-1.5*h],[-3.3+0.75*h,1.55-1.75*h],[-3.22+0.85*h,0.95-1.6*h],[-2.85+0.55*h,1.6-1.2*h],[-2.15+0.1*h,2.2-0.85*h],[-1.2,2.68-0.35*h]]); fill(col.velum);
  // --- epiglottis and folds
  smooth([[-1.3,-4.0],[-1.75,-2.9],[-1.98,-2.75],[-1.95,-3.4],[-1.62,-4.6+0.5*L],[-1.35,-5.2+L]]); fill(col.velum);
  for(const s of [-1,1]){ const o=(opt.gap||0)*1.6, k=q=>gy+L+q*low_; smooth([[gx+s*1.0,k(0.42)],[gx+s*(0.10+o),k(0.10)],[gx+s*(0.06+o),k(-0.03)],[gx+s*(0.16+o),k(-0.2)],[gx+s*1.0,k(-0.7)]]); fill(col.fold); }
}
