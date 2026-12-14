// Normalized, seekable helpers. No timers or global random state.
(function (root) {
  'use strict';
  const clamp = t => Math.max(0, Math.min(1, t));
  const ease = t => 1 - (1 - clamp(t)) ** 3;
  const lerp = (a, b, t) => a + (b - a) * t;
  const tau = 2 * Math.PI;
  const requireCount = n => {
    if (!Number.isInteger(n) || n < 1) throw Error('Expected positive count');
  };
  // Exact endpoints and a small, damped overshoot.
  function accent(t) {
    const u = clamp(t) - 1;
    return 1 + 1.85 * u ** 3 + .85 * u ** 2;
  }
  function morph(from, to, t) {
    if (!from.length || from.length !== to.length) throw Error('Match contour points first');
    return from.map(([x,y], i) => [lerp(x,to[i][0],ease(t)),lerp(y,to[i][1],ease(t))]);
  }
  function liquid(w,h,t,amount=.065) {
    const u = clamp(t);
    const edge = Array.from({length:65}, (_,i) => {
      const x = i/64;
      const ripples = Math.sin(tau*(2*x-u)) + .36*Math.sin(tau*(3*x+u));
      return [w*x, h*clamp(ease(u)+amount*ripples*Math.sin(Math.PI*u))];
    });
    return [[0,0],...edge,[w,0]];
  }
  function glitch(ctx,src,t,amount=.05) {
    const {width:w,height:h}=src, u=clamp(t);
    const amp = 4*u*(1-u)*w*amount;
    for(let y=0;y<h;) {
      const size=Math.min(h-y,3+((y*31+Math.floor(24*u))%23));
      const shift=Math.round(amp*Math.sin(y*17+Math.floor(u*12)));
      ctx.drawImage(src,0,y,w,size,shift,y,w,size);
      if(shift)ctx.drawImage(src,0,y,w,size,shift-Math.sign(shift)*w,y,w,size);
      y+=size;
    }
  }
  // Rotate a 3D point around the Y axis and project to screen pixels.
  function camera3d([x,y,z],angle,focal=900) {
    const c=Math.cos(angle),s=Math.sin(angle);
    const depth=focal+z*c-x*s;
    if(depth<=0) return null;
    return [(x*c+z*s)*focal/depth,y*focal/depth,focal/depth];
  }
  function kinetic(i,count,t,stagger=.08) {
    requireCount(count);
    const delay=Math.min(Math.max(0,stagger),.65/count);
    const u=clamp((t-i*delay)/(1-(count-1)*delay));
    return {opacity:ease(u),y:1-accent(u),scale:.82+.18*accent(u)};
  }
  // src is a separate raster surface. Set ctx dimensions to match.
  function displacement(ctx,src,t,amount=.04) {
    const {width:w,height:h}=src,u=clamp(t);
    for(let x=0;x<w;x+=2) {
      const dy=Math.round(h*amount*Math.sin(tau*(x/w*2-u))*Math.sin(Math.PI*u));
      const width=Math.min(2,w-x);
      ctx.drawImage(src,x,0,width,h,x,dy,width,h);
    }
  }
  function particles(count,t,radius,seed=42) {
    requireCount(count);
    const u=clamp(t);
    let state=seed>>>0;
    const random=()=>((state=(Math.imul(state,1664525)+1013904223)>>>0)/4294967296);
    return Array.from({length:count},()=>{
      const a=random()*tau, r=ease(u)*radius*(.45+.55*random());
      return {x:r*Math.cos(a),y:r*Math.sin(a)+radius*.18*u*u,
              size:2+6*random(),alpha:Math.max(0,1-u*u)};
    });
  }
  function parallax(dx,dy,depth,t) {
    const k=clamp(depth)*ease(t);
    return [k*dx,k*dy];
  }
  function shape(w,h,t,x=w/2,y=h/2) {
    return [x,y,ease(t)*Math.hypot(Math.max(x,w-x),Math.max(y,h-y))];
  }
  // Normalized source position for each output time. Monotone, unit duration.
  function speedRamp(t,strength=.75) {
    const u=clamp(t);
    return u-clamp(strength)*Math.sin(tau*u)/tau;
  }
  // Local translation search between two ImageData frames, SAD on luminance.
  function track(prev,next,x,y,r=6,search=12) {
    requireCount(r); requireCount(search);
    const {width:w,height:h}=prev;
    if(w!==next.width || h!==next.height) throw Error('Frame size mismatch');
    x=Math.round(x); y=Math.round(y);
    if(x<r||x>=w-r||y<r||y>=h-r)throw RangeError('Patch outside frame');
    const luma=(f,k)=> (f.data[k]*3+f.data[k+1]*6+f.data[k+2])/10;
    let best=Infinity,second=Infinity,bx=x,by=y;
    for(let j=Math.max(r,y-search);j<=Math.min(h-r-1,y+search);j++){
      for(let i=Math.max(r,x-search);i<=Math.min(w-r-1,x+search);i++){
        let err=0;
        for(let v=-r;v<=r;v++)for(let u=-r;u<=r;u++)
          err+=Math.abs(luma(prev,4*((y+v)*w+x+u))-luma(next,4*((j+v)*w+i+u)));
        if(err<best){second=best;best=err;bx=i;by=j}
        else if(err<second)second=err;
      }
    }
    return {x:bx,y:by,error:best/(2*r+1)**2,ambiguous:second<=best*1.05+1};
  }
  function textDistort(ctx,src,t,amount=.48) {
    const {width:w,height:h}=src,u=clamp(t);
    for(let x=0;x<w;x++){
      const height=h*(1-amount*Math.sin(Math.PI*u)*Math.sin(Math.PI*x/w));
      ctx.drawImage(src,x,0,1,h,x,(h-height)/2,1,height);
    }
  }
  const api={accent,morph,liquid,glitch,camera3d,kinetic,displacement,particles,parallax,shape,speedRamp,track,textDistort};
  if(typeof module!=='undefined'&&module.exports) module.exports=api;
  else root.MotionFX=api;
})(globalThis);
