// Run with node --test tests/effects.cjs. Chromium and puppeteer-core required.
const test = require('node:test');
const assert = require('node:assert/strict');
const {join} = require('node:path');
const file=join(__dirname,'../.agents/skills/motion-effects/scripts/effects.js');
const f=require(file);
test('timing, camera and geometry',()=>{
 assert.equal(f.speedRamp(0),0);
 assert.equal(f.speedRamp(1),1);
 for(let i=1;i<=300;i++)assert.ok(f.speedRamp(i/300)>f.speedRamp((i-1)/300));
 assert.ok(f.accent(.7)>1);
 assert.equal(f.accent(1),1);
 assert.equal(f.camera3d([0,1,-950],0),null);
 assert.deepEqual(f.camera3d([2,1,0],0),[2,1,1]);
 assert.throws(()=>f.morph([[1,2]],[],.5));
 assert.deepEqual(f.parallax(100,50,.5,1),[50,25]);
 assert.deepEqual(f.kinetic(5,6,1),{opacity:1,y:0,scale:1});
 assert.ok(f.shape(200,200,1,0,0)[2]>=Math.sqrt(80000));
 assert.deepEqual(f.particles(15,.6,80),f.particles(15,.6,80));
});
test('12 browser fixtures and repeatable seeking',async()=>{
 const browser=await require('puppeteer-core').launch({executablePath:process.env.CHROME_BIN||'/usr/bin/chromium',args:process.env.NO_SANDBOX?['--no-sandbox']:[]});
 try{
 const page=await browser.newPage();
 await page.setViewport({width:960,height:405});
 await page.setContent('<style>body{margin:0;line-height:0}</style>');
 await page.addScriptTag({path:file});
 const result=await page.evaluate(()=>{
  const f=MotionFX;
  function canvas(){const c=document.createElement('canvas');c.width=240;c.height=135;return c}
  const src=canvas(), g=src.getContext('2d');
  g.fillStyle='#ffc386';g.font='bold 46px sans-serif';g.textAlign='center';g.fillText('MOTION',120,82);
  const patch=x=>{const c=canvas().getContext('2d');c.fillStyle='white';c.fillRect(x-5,60,11,11);return c.getImageData(0,0,240,135)};
  const mark=f.track(patch(60),patch(69),60,65);
  const blank=f.track(patch(60),patch(69),120,65);
  const out=[];
  for(let i=0;i<12;i++){
   const c=canvas(),ctx=c.getContext('2d');
   document.body.append(c);
   function draw(t){
    ctx.fillStyle='#11152e';ctx.fillRect(0,0,240,135);
    ctx.fillStyle='#ffc386';ctx.strokeStyle='#f07979';ctx.lineWidth=3;
    function poly(points){ctx.beginPath();points.forEach(([x,y])=>ctx.lineTo(x,y));ctx.closePath();ctx.fill()}
    switch(i){
     case 0: poly(f.morph([[70,20],[170,20],[170,115],[70,115]],[[120,10],[220,65],[120,120],[20,65]],t));break;
     case 1: poly(f.liquid(240,135,t));break;
     case 2:f.glitch(ctx,src,t);break;
     case 3:poly([[-85,-42],[85,-42],[85,42],[-85,42]].map(([x,y])=>{let [u,v]=f.camera3d([x,y,0],t*2,260);return [120+u,67+v]}));break;
     case 4:ctx.font='bold 32px sans-serif';[...'MOTION'].forEach((s,j)=>{const m=f.kinetic(j,6,t);ctx.globalAlpha=m.opacity;ctx.fillText(s,30+j*30,74+45*m.y)});ctx.globalAlpha=1;break;
     case 5:f.displacement(ctx,src,t,.16);break;
     case 6:for(let a of f.particles(40,t,80)){ctx.globalAlpha=a.alpha;ctx.fillRect(120+a.x,65+a.y,a.size,a.size)}ctx.globalAlpha=1;break;
     case 7:for(let d of [.2,.5,.8]){const [x,y]=f.parallax(175,18,d,t);ctx.fillRect(25+x,100-100*d+y,45,26)}break;
     case 8:ctx.beginPath();ctx.arc(...f.shape(240,135,t),0,Math.PI*2);ctx.fill();break;
     case 9:ctx.fillRect(15+190*f.speedRamp(t),50,28,28);break;
     case 10:{const x=60+Math.round(10*t),p=f.track(patch(60),patch(x),60,65);ctx.fillRect(x-5,60,11,11);ctx.strokeRect(p.x-13,p.y-13,26,26);break}
     case 11:f.textDistort(ctx,src,t);break;
    }
    return c.toDataURL();
   }
   const first=draw(.37),other=draw(.8);
   out.push(first!==other && draw(.37)===first);
  }
  return {mark,blank,out};
 });
 assert.equal(result.mark.x,69);assert.equal(result.mark.y,65);
 assert.equal(result.mark.ambiguous,false);assert.equal(result.blank.ambiguous,true);
 assert.deepEqual(result.out,Array(12).fill(true));
 if(process.env.PREVIEW)await page.screenshot({path:process.env.PREVIEW});
 }finally{await browser.close()}
});
