const fs=require("node:fs");
const vm=require("node:vm");
const path=require("node:path");
const assert=require("node:assert/strict");
const W=vm.createContext({});
vm.runInContext(fs.readFileSync(path.join(__dirname,"../app/physics/World.js"),"utf8"),W);
const m={reserved:[0,42,0,0],windows:[
  {key:"top",x:0,y:62,w:1800,h:600,rank:3},
  {key:"A",x:200,y:350,w:650,h:200,rank:2,floating:true},
  {key:"B",x:400,y:290,w:200,h:300,rank:1,floating:true},
  {key:"C",x:1100,y:600,w:515,h:350,rank:0,floating:true},
]};
const bounds=W.bounds(m,1920,1080,2);
for (const size of [96,192,288,512,768,1024]) {
  assert.equal(W.fitSize(size,m,1920,1080,39),size)
  const actual=W.fitSize(size,m,1280,720,39)
  const b=W.bounds(m,1280,720,actual/96,39)
  assert(actual<=size && b.left<=b.right && b.top<=b.floor)
}
assert.equal(bounds.left,68)
assert.equal(W.bounds(m,1920,1080,3,39).right,1920-39*3)
const edges=W.platforms(m,bounds,2);
assert.equal(edges.filter(e=>e.key==="A").length,2);
assert.equal(edges.some(e=>e.key==="top"),false);
assert.equal(W.hit(edges,510,200,960).key,"B");
assert.equal(W.hit(edges,320,200,960).key,"A");
assert.equal(W.hit(edges,460,500,1080).key,"floor");
assert.equal(W.hit(edges,460,600,100),null);
let count=0;
for(const dt of [.007,.016,.025,.049]){
  for(const start of [[260,1077],[1450,600],[500,290]]){
    const [x,y]=start;
    const destX=1250, destY=600;
    if(y===destY)continue;
    const jump=W.leap(x,y,destX,destY,bounds.top,3100);
    let p={x,y,...jump};
    for(let j=0;j<1000 && !p.support;++j){
      p=W.step(p.x,p.y,p.vx,p.vy,dt,bounds,3100,edges);
      assert(p.y>=bounds.top && p.y<=bounds.floor);
    }
    assert.equal(p.support.key,"C");
    ++count;
  }
}
console.log('Geometry, occlusion, upward pass, '+count+' ballistic landings OK');
const a={key:"a",left:100,right:420,y:560}
const b={key:"b",left:750,right:755,y:560}
const same=[edges[0],a,b]
assert(W.destinations(same,a,2,bounds.top).includes(b))
for(const dt of [.016,.028,.049]){
  let p={x:250,y:a.y,...W.leap(250,a.y,752,b.y,bounds.top,3100)}
  for(let i=0;i<100 && !p.support;++i)
    p=W.step(p.x,p.y,p.vx,p.vy,dt,bounds,3100,same)
  assert.equal(p.support?.key,'b')
  assert(Math.abs(p.x-752)<1e-5)
}
console.log('Same-height transfer and 5-pixel landing at variable frame times OK')
