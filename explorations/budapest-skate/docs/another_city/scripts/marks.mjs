// Robots at every landmark, many short rides; lists every fault and does not stop at the first.
//   DATA_DIR=<packed city> node marks.mjs <part> <parts> <runs> [seed] [name,name]      GAME=<folder of the game>/ when this file lies elsewhere; TRACE=120 prints what he did before a fault; SIMPLE=0|1 one mode only
import { fileURLToPath } from 'node:url';
const R = process.env.GAME ?? fileURLToPath(new URL('../../../', import.meta.url));                  // docs/another_city/scripts lies three folders below the game
const { Game, cityIndex, landmarks } = await import(R+'tests/skate_world.mjs'); const { rng } = await import(R+'web/src/core/math.js');
const { randomPlayer, goodPlayer, run } = await import(R+'tests/skate_robot.mjs'); const { Street } = await import(R+'tests/street_world.mjs');
const { Edges } = await import(R+'web/src/world/edges.js'); const { Skate } = await import(R+'web/src/game/skate.js'); const { Chase } = await import(R+'web/src/game/chase.js');
const [part,parts,runs]=process.argv.slice(2,5).map(Number), SEED=+(process.argv[5]??1), only=process.argv[6]?.split(',');
const marks=await landmarks(), have2=new Set(cityIndex().regions.map(r=>r.rx+','+r.rn)); let n=0, all=0;
for (const [j,m] of marks.entries()) {
  if (only ? !only.includes(m.name) : j%parts!==part) continue; const r=rng(SEED*1000+j);
  const near=new Set(); for (const a of [-1,0,1]) for (const b of [-1,0,1]) { const k=Math.floor((m.x+a*(m.reach+120))/1024)+','+Math.floor(-(m.z+b*(m.reach+120))/1024); if (have2.has(k)) near.add(k); }
  const g=new Game([Edges,Street,Skate,Chase]); await g.load([...near].map(k=>k.split(',').map(Number))); await g.init(); g.skate.simple=process.env.SIMPLE?process.env.SIMPLE==="1":n%2===0; n++;
  for (const o of marks) if (Math.hypot(o.x-m.x,o.z-m.z)<m.reach+400) { const c=o.chunk(); if (c) g.solid.world.add('landmark:'+o.name,c); }
  const faults=[];
  for (let q=0;q<runs;q++) { const a=r()*6.28, d=Math.min(m.reach,90)*(0.4+r()*0.7)+8; g.skate.place(m.x+Math.sin(a)*d,m.z-Math.cos(a)*d,a+Math.PI+r()-0.5);
    for (let i=0;i<900&&(g.skate.waiting||!g.solid.done||!g.edges.done);i++) g.frame(0);
    const P=(q%3?goodPlayer:randomPlayer)(SEED*100+j*31+q), log=[]; const w=run(g,(i,t,h)=>{P(i,t,h); if(process.env.TRACE) log.push([t.toFixed(2),g.skate.state,...g.skate.p.map(x=>x.toFixed(2)),g.skate.surf,g.skate.s.toFixed(1),g.skate.why??''].join(' '));},20);
    for (const f of w.bad) f.run=q; faults.push(...w.bad); if (process.env.TRACE && w.bad.length && !w.shown) { const i=Math.round(w.bad[0].t*60); console.log('run',q,w.bad[0].what); console.log(log.slice(Math.max(0,i-(+process.env.TRACE)),i+4).filter((x,i)=>i%3===0).join('\n')); } }
  all+=faults.length; if (faults.length) { console.log(m.name, faults.length); for (const f of faults.slice(0,8)) console.log('   ',JSON.stringify(f)); }
}
console.log(`part ${part}: ${n} landmarks, ${all} faults`);
