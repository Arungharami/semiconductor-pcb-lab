/* Small orthographic WebGL renderer. Pads, bores and tracks use KiCad millimeters.
   Lead shapes, board thickness and package heights are teaching approximations. */
function mountBoard(root,data,select){
  const $=s=>root.querySelector(s), surface=$('canvas'), gl=surface.getContext('webgl',{antialias:true,alpha:true,preserveDrawingBuffer:true});
  if(!gl){
    $('.camera').hidden=$('details').hidden=true;
    $('small').textContent='2D placement · WebGL unavailable. Open the layout for layer and net inspection.';
    return ()=>{};
  }
  $('img').hidden=true;surface.hidden=false;
  const program=gl.createProgram();
  function shader(type,source){
    const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);
  }
  shader(gl.VERTEX_SHADER,'attribute vec3 p;attribute vec4 c;varying vec4 color;void main(){gl_Position=vec4(p,1.);color=c;}');
  shader(gl.FRAGMENT_SHADER,'precision mediump float;varying vec4 color;void main(){gl_FragColor=color;}');
  gl.linkProgram(program);gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  for(const [name,n,start] of [['p',3,0],['c',4,12]]){
    const i=gl.getAttribLocation(program,name);gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(i,n,gl.FLOAT,false,28,start);
  }
  gl.enable(gl.DEPTH_TEST);gl.depthFunc(gl.LEQUAL);gl.enable(gl.BLEND);gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);
  let yaw=-.38,tilt=.74,scale=1,tx=0,ty=0,explode=false,selected='',net='',drag=null,targets=[];
  const [w,h]=data.size, {cos,sin,PI}=Math;
  const order=[...data.parts].sort((a,b)=>'RDCQUJS'.indexOf(a.ref[0])-'RDCQUJS'.indexOf(b.ref[0]));
  function draw(){
    const W=surface.clientWidth,H=surface.clientHeight;
    if(!W||!H)return;
    const ratio=Math.min(devicePixelRatio||1,2);
    surface.width=W*ratio;surface.height=H*ratio;
    gl.viewport(0,0,surface.width,surface.height);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    const fit=scale*1.035*Math.min(W/(Math.abs(cos(yaw))*w+Math.abs(sin(yaw))*h+5),H/(Math.abs(cos(tilt))*(Math.abs(sin(yaw))*w+Math.abs(cos(yaw))*h)+Math.abs(sin(tilt))*(explode?32:13)+6));
    const project=([x,y,z])=>{
      x-=w/2;y-=h/2;z-=explode?4:1.8;
      const u=x*cos(yaw)-y*sin(yaw),v=x*sin(yaw)+y*cos(yaw);
      return [(u*fit+tx)*2/W,((z*sin(tilt)-v*cos(tilt))*fit-ty)*2/H,-(v*sin(tilt)+z*cos(tilt))/180];
    };
    const v=[];
    const face=(list,color,light=1,alpha=1)=>{
      const rgb=[color>>16,(color>>8)&255,color&255].map(c=>Math.min(1,c/255*light));
      const points=list.map(project);
      for(let i=2;i<points.length;i++)for(const p of [points[0],points[i-1],points[i]])v.push(...p,...rgb,alpha);
    };
    const prism=(xy,z1,z2,c,a=1)=>{
      const bottom=xy.map(p=>[...p,z1]),top=xy.map(p=>[...p,z2]);
      face(bottom,c,.92,a);face(top,c,1,a);
      for(let i=0;i<xy.length;i++){
        const j=(i+1)%xy.length;
        face([bottom[i],bottom[j],top[j],top[i]],c,.76+.24*cos(i*2*PI/xy.length+yaw),a);
      }
    };
    const box=(x,y,z,wide,tall,d,c,a=1)=>prism([[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,j])=>[x+i*wide/2,y+j*tall/2]),z,z+d,c,a);
    const barrel=(x,y,z,r,d,c)=>prism(Array.from({length:16},(_,i)=>[x+r*cos(i*PI/8),y+r*sin(i*PI/8)]),z,z+d,c);
    const highlight=0xffee76, metal=0xd4dbe1, body=0x293444;
    const copper=n=>net&&n===net?highlight:net?0x925b43:0xf1a264;
    const show=side=>(side!=='front'||data.tracks.some(t=>t[5]==='front'))&&['All copper',side==='front'?'Front only':'Bottom only'].includes($('.metal').value);
    const level=side=>(side==='front'?1:-1)*(explode?4:.84);
    for(const [x,y,u,b,t,side,n] of data.tracks)if(show(side)){
      const dist=Math.hypot(u-x,b-y)||1,dx=-(b-y)*t/(2*dist),dy=(u-x)*t/(2*dist),z=level(side);
      prism([[x-dx,y-dy],[x+dx,y+dy],[u+dx,b+dy],[u-dx,b-dy]],z-.02,z+.02,copper(n));
    }
    targets=[];$('.labels').replaceChildren();
    for(const [i,p] of order.entries()){
      const visible=i<+$('.sequence').value&&(!$('.only').checked||p.ref===selected);
      const [l,t,bw,bh]=p.box, x=l+bw/2,y=t+bh/2, back=p.side==='back';
      const z=back?(explode?-12:-2.6):(explode?10:1.6);
      const hot=p.ref===selected;
      for(const pad of p.pads){
        const [u,b]=pad.at;
        for(const side of pad.layers)if(show(side)){
          const a=level(side);
          barrel(u,b,a-.05,Math.min(...pad.size)/2,.1,copper(pad.net));
          if(pad.hole[0])barrel(u,b,a-.08,pad.hole[0]/2,.16,0x1b1c22);
        }
        if(pad.hole[0]){
          barrel(u,b,-.825,pad.hole[0]/2,1.65,0x1f2528);
          if(visible){barrel(u,b,explode?6:-1.5,.19,z+2-(explode?6:-1.5),metal);if(!explode)barrel(u,b,-1.16,.58,.21,metal);}
        }
        if(visible&&p.ref[0]==='J'){
          box(u,b,z,2.15,2.15,2,hot?highlight:body);box(u,b,z+2,.6,.6,4,0xe7c27b);
        }
      }
      if(!visible)continue;
      const axial=/^R\d/.test(p.ref)||(/^D/.test(p.ref)&&!/LED/i.test(p.value));
      if(axial){
        const horizontal=bw>bh;
        box(x,y,z,horizontal?bw*.87:.42,horizontal?.42:bh*.87,.55,metal);
        box(x,y,z,horizontal?bw*.56:2,horizontal?2:bh*.56,1.65,hot?highlight:p.ref[0]==='R'?0x76bcd6:body);
        for(const j of [-1,0,1])box(x+(horizontal?j:0),y+(horizontal?0:j),z+1.66,horizontal?.32:2,horizontal?2:.32,.05,[0x613e28,0xcd6349,0xe8c870][j+1]);
      }else if(/^D/.test(p.ref)||/^C/.test(p.ref)||(/^Q/.test(p.ref)&&!back)){
        const led=p.ref[0]==='D',radial=p.footprint.includes('Radial');
        const r=Math.min(bw,bh)*.39;
        barrel(x,y,z,r,led?4:radial?6:3.6,hot?highlight:led?0xee454b:radial?0x2465ae:p.ref[0]==='C'?0xe39e3e:body);
        if(radial)barrel(x,y,z+6,r*.9,.14,metal);
        if(led)barrel(x,y,z+4,r*.72,.5,0xff8b7d);
      }else if(p.ref[0]!=='J'){
        box(x,y,z,bw*.84,bh*.85,back?1.4:2.7,hot?highlight:body);
        if(/^U/.test(p.ref)){
          const [u,b]=p.pads[0].at;
          barrel(x+(u-x)*.63,y+(b-y)*.75,z+2.71,.47,.1,metal);
        }
        if(/^SW|^RV/.test(p.ref))barrel(x,y,z+2.7,Math.min(bw,bh)*.24,1.6,metal);
      }
      const [a,b,depth]=project([x,y,z+3]),px=(a+1)*W/2,py=(1-b)*H/2;
      targets.push({px,py,depth,ref:p.ref});
      if($('.text').checked){
        const label=document.createElement('button');
        label.textContent=p.ref;label.className=hot?'hot':'';
        label.style.left=px+'px';label.style.top=py+'px';label.onclick=()=>select(p.ref);$('.labels').append(label);
      }
    }
    const count=v.length/7;
    const alpha=+$('.opacity').value/100;
    box(w/2,h/2,-.8,w,h,1.6,$('.mask').checked?0x137457:0xb48242,alpha);
    gl.bufferData(gl.ARRAY_BUFFER,new Float32Array(v),gl.DYNAMIC_DRAW);
    gl.drawArrays(gl.TRIANGLES,0,count);
    if(alpha<1)gl.depthMask(false);
    gl.drawArrays(gl.TRIANGLES,count,v.length/7-count);gl.depthMask(true);
  }
  surface.onpointerdown=e=>{
    surface.setPointerCapture(e.pointerId);
    drag={x:e.clientX,y:e.clientY,yaw,tilt,tx,ty,pan:e.shiftKey||e.button===1};
  };
  surface.onpointermove=e=>{
    if(!drag)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
    if(drag.pan){tx=drag.tx+dx;ty=drag.ty+dy;}else{yaw=drag.yaw+dx*.012;tilt=drag.tilt+dy*.012;}
    draw();
  };
  surface.onpointerup=e=>{
    if(drag&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<5){
      const r=surface.getBoundingClientRect();
      const d=p=>Math.hypot(p.px-e.clientX+r.left,p.py-e.clientY+r.top);
      const hit=targets.sort((a,b)=>d(a)-d(b))[0];
      if(hit&&d(hit)<28)select(hit.ref);
    }drag=null;
  };
  surface.onpointercancel=()=>drag=null;
  for(const b of root.querySelectorAll('[data-cam]'))b.onclick=()=>{
    switch(b.dataset.cam){
      case 'orbit':yaw+=PI/8;break;
      case 'top':tilt=yaw=0;tx=ty=0;break;
      case 'bottom':tilt=PI;yaw=PI;tx=ty=0;break;
      case 'in':scale=Math.min(4,scale*1.2);break;
      case 'out':scale=Math.max(.4,scale/1.2);break;
      case 'explode':explode=!explode;break;
      case 'full':root.classList.toggle('expanded');b.textContent=root.classList.contains('expanded')?'Exit fullscreen':'Fullscreen';break;
      default:scale=1;tx=ty=0;tilt=.74;yaw=-.38;explode=false;
    }
    $('[data-cam=explode]').setAttribute('aria-pressed',String(explode));draw();
  };
  document.addEventListener('keydown',e=>{if(e.key==='Escape'&&root.classList.contains('expanded'))$('[data-cam=full]').click();});
  root.oninput=draw;new ResizeObserver(draw).observe(surface);
  return (ref,signal)=>{selected=ref;net=signal;draw();};
}
if(document.querySelector('#demo'))(async()=>{
  const root=document.querySelector('#demo .scene');
  const data=await (await fetch('/board-data/'+root.dataset.scene+'.json')).json();
  const part=document.querySelector('#demoPart'),net=document.querySelector('#demoNet');
  const render=mountBoard(root,data,ref=>{part.value=ref;part.onchange();});
  for(const p of data.parts)part.add(new Option(p.ref+' · '+p.value,p.ref));
  net.add(new Option('All nets',''));
  for(const n of new Set(data.parts.flatMap(p=>p.pads.map(a=>a.net))))if(n)net.add(new Option(n,n));
  part.onchange=net.onchange=()=>{
    document.querySelector('#demoRole').textContent=data.parts.find(p=>p.ref===part.value).role;
    render(part.value,net.value);
  };
  part.value='Q1';part.onchange();
})();
