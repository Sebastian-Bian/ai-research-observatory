// Decorative generative drawings for research topics, not data visualizations.
function illustrate(hero, mode = 0) {
  if (!hero) return;
  const w = 860, h = 360, pi = Math.PI, ctx = hero.getContext("2d");
  hero.width = w * 2; hero.height = h * 2; ctx.scale(2, 2);
  let seed = 963;
  const random = () => (seed = 48271 * seed % 2147483647) / 2147483647;
  const dot = (x, y, r, col) => {
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, r, 0, 2*pi); ctx.fill();
  };
  for (let i = 0; i < 1600; i++)
    dot(random()*w, random()*h, random()*.95+.1, 'rgba(196,214,255,'+random()*.55+')');
  ctx.lineWidth=.75;
  for(let x=28;x<w;x+=49)for(let y=10;y<h;y+=49){
    ctx.fillStyle='rgba(174,200,255,.17)';
    ctx.fillRect(x-2.5,y,5,.75);ctx.fillRect(x,y-2.5,.75,5);
  }
  const pal = [['#604dff','#7184ff','#58dfff','#c1fbff','#a295ff','#675bff'],
    ['#2389eb','#7afff5','#30c6cd','#d2fffb','#54d6ff','#6373ff'],
    ['#9061f4','#ff98db','#c0b3ff','#eef5ff','#929aff','#7660f7']][mode];
  // Interleaved filaments on a rotating torus, with a gentle perspective projection.
  function pos(t, v) {
    const a = (mode===1?3:2)*t+.63*Math.sin(3*t)+v*.82;
    const R=170+49*Math.cos(a),r=65+30*Math.sin(t*3+.8);
    let x=(R+r*Math.cos(v))*Math.cos(t), y=(R+r*Math.cos(v))*Math.sin(t),
        z=r*Math.sin(v)+75*Math.sin(t*(mode===2?3:2)+mode*.8);
    const y1=y*.59-z*.81,z1=y*.81+z*.59;
    return [533+(x*.87+y1*.49)*(1+z1/1600)*1.08,183+(-x*.49+y1*.87)*(1+z1/1600)*.92,z1];
  }
  for(let q=0;q<3;q++){
    const v=pi*q*.76;
    ctx.beginPath();
    for(let i=0;i<=500;i++){const [x,y]=pos(2*pi*i/500,v);ctx.lineTo(x,y)}
    ctx.lineWidth=33;ctx.filter='blur(19px)';ctx.strokeStyle=pal[q+1]+'38';ctx.stroke();ctx.filter='none';
  }
  for(let i=0;i<145;i++){
    const v=i*pi*2/145;
    ctx.beginPath();
    for(let j=0;j<=380;j++){
      const t=2*pi*j/380;
      const [x,y,z]=pos(t,v);
      ctx.lineTo(x,y);
    }
    ctx.lineWidth=i%9===0?.85:.45;
    const gr=ctx.createLinearGradient(270,315,815,16);
    pal.forEach((c,k)=>gr.addColorStop(k/5,c+(i%9===0?'b8':'66')));
    ctx.strokeStyle=gr;ctx.stroke();
  }
  for(let i=0;i<22000;i++){
    const v=Math.floor(random()*110)*2*pi/110,t=random()*2*pi;
    let [x,y,z]=pos(t,v);
    const extra=random()**10;
    x+=(random()-.5)*extra*180;y+=(random()-.5)*extra*125;
    const c=pal[Math.min(5,Math.floor((Math.sin(t+v+mode)+1)*2.98))];
    ctx.globalAlpha=Math.max(.13,.57+z/770-extra*.2);
    dot(x,y,random()**3*1.2+.29,c);
  }
  ctx.globalAlpha=1;
  ctx.save();ctx.translate(542,191);ctx.rotate(-.43);
  for(let i=0;i<3;i++){
    ctx.beginPath();ctx.ellipse(0,0,337+39*i,72+24*i,0,0,2*pi);
    ctx.lineWidth=.7;ctx.strokeStyle='#aabaff60';ctx.stroke();
    const a=2.8+i*2.91;
    const x=(337+39*i)*Math.cos(a), y=(72+24*i)*Math.sin(a);
    dot(x,y,8,'#90c8ff35');dot(x,y,2.8,'#e8faff');
  }
  ctx.restore();
}
function tile(kind, n) {
  const theme=[['#e5ebff','#3859f0','#8964ff'],['#d9f5f1','#008b9e','#42c9b6'],
    ['#f1e9ff','#744bd4','#cd78da'],['#ffefdb','#e07835','#f6b852'],
    ['#e3f2ff','#2879d9','#41b4fb'],['#eeeefe','#5255b0','#8c9deb']];
  const [bg,ink,soft]=theme[kind%6];let s='';
  if(kind===0||kind===4){
    for(let i=0;i<22;i++)s+='<ellipse cx="68" cy="48" rx="'+(46-i*.6)+'" ry="'+(13+i*.42)+'" transform="rotate('+(i*5+n%150)+' 68 48)" stroke="'+(i%4?ink:soft)+'" stroke-width=".85"/>';
  }else if(kind===1){
    for(let i=0;i<30;i++){
      const z=i/29;
      s+='<path d="M-5 '+(62+20*z)+' Q 25 '+(12+49*z)+' 47 '+(43+28*z)+' T 89 '+(27+33*z)+' T 146 '+(27+35*z)+'" stroke="'+(i%3?ink:soft)+'" stroke-width=".8"/>';
    }
  }else{
    for(let i=0;i<16;i++)for(let j=0;j<11;j++){
      const a=.52+.46*Math.cos(i*.65+j*.42+n);
      s+='<circle cx="'+(i*9)+'" cy="'+(j*9+3)+'" r="'+(3.8*a).toFixed(1)+'" fill="'+(i+j>13?ink:soft)+'"/>';
    }
  }
  return '<svg class="tile" viewBox="0 0 136 96" fill="none" aria-hidden="true"><rect width="136" height="96" fill="'+bg+'"/>'+s+'</svg>';
}
