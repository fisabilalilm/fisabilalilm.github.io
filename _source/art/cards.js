// Draws the course art (960x540) and the share pictures (1200x630) into site_assets. Run: node _source/art/cards.js [slug ...]
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');const A=path.resolve(__dirname,'../site_assets'),C=path.resolve(__dirname,'../content');
const site=JSON.parse(fs.readFileSync(C+'/site.json')),font=fs.readFileSync(A+'/fonts.css','utf8').replace(/url\(\/assets\/fonts\/([^)]+)\)/g,(m,f)=>`url(data:font/woff2;base64,${fs.readFileSync(A+'/fonts/'+f).toString('base64')})`);
const logo='data:image/png;base64,'+fs.readFileSync(A+'/logo-512.png').toString('base64');
const P=(f,a,b,n)=>{let s='';for(let i=0;i<=n;i++){const t=a+(b-a)*i/n,[x,y]=f(t);s+=(i?'L':'M')+x.toFixed(1)+' '+y.toFixed(1)}return s};
const ART={
 // a closed curve that winds three times around a fixed point: the winding number, Lecture 1
 topology:()=>{const c=P(t=>{const r=150+58*Math.cos(4*t/3+0.4);return[480+1.45*r*Math.cos(t),270+r*Math.sin(t)]},0,6*Math.PI,900);
  return `<path d="${c}" fill="none" stroke="#2bb3c0" stroke-width="18" opacity=".18"/><path d="${c}" fill="none" stroke="#5fd6df" stroke-width="5"/><circle cx="480" cy="270" r="26" fill="#f2b84b" opacity=".25"/><circle cx="480" cy="270" r="12" fill="#f2b84b"/>`},
 // one lit neuron with its weights, and behind it the network that it grows into
 ai:()=>{const X=[215,395,575,755],N=[4,5,5,3],y=(k,i)=>270+(i-(N[k]-1)/2)*92,w=(a,b,c)=>0.5+0.5*Math.sin(3.1*a+5.3*b+1.7*c);let s='';
  for(let k=0;k<3;k++)for(let i=0;i<N[k];i++)for(let j=0;j<N[k+1];j++){const on=k===0&&j===2||k===1&&i===2;s+=`<line x1="${X[k]}" y1="${y(k,i)}" x2="${X[k+1]}" y2="${y(k+1,j)}" stroke="${on?'#5fd6df':'#7486ad'}" stroke-width="${on?(2+6*w(k,i,j)).toFixed(1):1.4}" opacity="${on?.95:.45}"/>`}
  for(let k=0;k<4;k++)for(let i=0;i<N[k];i++){const me=k===1&&i===2;s+=(me?`<circle cx="${X[k]}" cy="${y(k,i)}" r="46" fill="#f2b84b" opacity=".22"/>`:'')+`<circle cx="${X[k]}" cy="${y(k,i)}" r="${me?27:15}" fill="${me?'#f2b84b':'#17264f'}" stroke="${me?'#f2b84b':k===0?'#5fd6df':'#8ea0c6'}" stroke-width="3.5"/>`}return s},
 // a qubit: its state is an arrow on the Bloch sphere, and a gate turns it along the lit arc
 'quantum-computing':()=>{const X=480,Y=270,R=205,az=-0.5,el=0.33,q=(x,y,z)=>{const u=x*Math.cos(az)+y*Math.sin(az),v=-x*Math.sin(az)+y*Math.cos(az);return[X+R*u,Y-R*(z*Math.cos(el)+v*Math.sin(el))]},g=(f,a,b)=>P(f,a,b,160),pi=Math.PI;
  const line=(d,c,w,o,x='')=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" opacity="${o}" stroke-linecap="round" ${x}/>`,eq=t=>q(Math.cos(t),Math.sin(t),0),me=f=>t=>q(Math.sin(t)*Math.cos(f),Math.sin(t)*Math.sin(f),Math.cos(t)),th=1.02,ph=-0.35,tip=me(ph)(th),n=q(0,0,1),s=q(0,0,-1);
  const a=Math.atan2(tip[1]-Y,tip[0]-X),h=(l,d)=>[tip[0]-l*Math.cos(a+d),tip[1]-l*Math.sin(a+d)].map(v=>v.toFixed(1)).join(' ');
  return `<circle cx="${X}" cy="${Y}" r="${R}" fill="#5fd6df" opacity=".07"/><circle cx="${X}" cy="${Y}" r="${R}" fill="none" stroke="#8ea0c6" stroke-width="3.5"/>`+line(g(eq,az,az+pi),'#7486ad',2.5,.55,'stroke-dasharray="3 11"')+line(g(eq,az-pi,az),'#7486ad',3,.95)+line(g(me(ph),0,pi),'#7486ad',2.5,.7)
   +line(`M${n.join(' ')}L${s.join(' ')}`,'#7486ad',2.5,.7,'stroke-dasharray="3 11"')+line(g(me(ph),0,th),'#2bb3c0',18,.25)+line(g(me(ph),0,th),'#5fd6df',6,1)+[n,s].map(p=>`<circle cx="${p[0]}" cy="${p[1]}" r="11" fill="#17264f" stroke="#5fd6df" stroke-width="4"/>`).join('')
   +line(`M${X} ${Y}L${h(16,0)}`,'#f2b84b',8,1)+`<path d="M${tip.map(v=>v.toFixed(1)).join(' ')}L${h(40,.42)}L${h(40,-.42)}Z" fill="#f2b84b"/><circle cx="${X}" cy="${Y}" r="9" fill="#f2b84b"/>`},
 // the first levels of the harmonic oscillator, each wave drawn at its own energy
 quantum:()=>{const H=[x=>1,x=>2*x,x=>4*x*x-2,x=>8*x**3-12*x],N=n=>1/Math.sqrt(2**n*[1,1,2,6][n]);let s=`<path d="${P(x=>[480+92*x,480-46*x*x],-3.05,3.05,200)}" fill="none" stroke="#f2b84b" stroke-width="5"/>`;
  for(let n=0;n<4;n++){const y=480-46*(2*n+1),w=Math.sqrt(2*n+1);s+=`<line x1="${480-92*w}" x2="${480+92*w}" y1="${y}" y2="${y}" stroke="#7486ad" stroke-width="2"/><path d="${P(x=>[480+92*x,y-50*N(n)*H[n](x)*Math.exp(-x*x/2)],-4,4,300)}" fill="none" stroke="#5fd6df" stroke-width="4.5"/>`}return s}};
const page=(w,h,inner)=>`<html><head><style>${font}*{margin:0;box-sizing:border-box}body{width:${w}px;height:${h}px;background:radial-gradient(circle at 50% 45%,#17264f,#0a1330 75%);color:#fff;overflow:hidden}</style></head><body>${inner}</body></html>`;
const svg=(k,st)=>`<svg viewBox="0 0 960 540" style="${st}">${ART[k]()}</svg>`;
(async()=>{const b=await chromium.launch(),p=await b.newPage();const shot=async(w,h,html,f,o)=>{await p.setViewportSize({width:w,height:h});await p.setContent(html);await p.evaluate(()=>document.fonts.ready);await p.screenshot({path:f,...o})};
 const extra=process.argv.slice(2).map(f=>JSON.parse(fs.readFileSync(f))),courses=site.courses.concat(extra);const card=(l,art,kick,title,sub)=>{const ar=l==='ar';return page(1200,630,`<div dir="${ar?'rtl':'ltr'}" style="position:absolute;inset:0;font-family:${ar?'Tajawal':'Inter,Tajawal'};padding:64px 70px;display:flex;flex-direction:column;justify-content:space-between">
  ${art?svg(art,`position:absolute;${ar?'left:-85px':'right:-85px'};top:120px;width:700px;opacity:.95`):`<img src="${logo}" style="position:absolute;${ar?'left:80px':'right:80px'};top:135px;width:360px;border-radius:50%">`}
  <div style="display:flex;align-items:center;gap:18px;font-weight:800;font-size:34px;position:relative">${art?`<img src="${logo}" width="72" height="72" style="border-radius:50%">`:''}${site['name_'+l]}</div>
  <div style="position:relative;max-width:${art?600:620}px"><div style="color:#f2b84b;font-weight:700;font-size:32px;margin-bottom:14px">${kick}</div><div style="font-weight:800;font-size:${title.length>34?56:66}px;line-height:1.25;text-wrap:balance">${title}</div></div>
  <div style="font-size:28px;color:#cdd7ec;position:relative">${sub}</div></div>`)};
 for(const l of ['ar','en']){const ar=l==='ar';await shot(1200,630,card(l,null,ar?'مقرّرات، وأفلام، ومقاطع قصيرة':'Courses, films and short videos',site['tagline_'+l],'fisabilalilm.com'),`${A}/share-${l}.jpg`,{type:'jpeg',quality:84});
  for(const c of courses){const d=c.inline||JSON.parse(fs.readFileSync(C+'/'+c.data));await shot(1200,630,card(l,c.slug,c['count_'+l],d.title[l],`fisabilalilm.com/${c.slug}`),`${c.out||A}/share-${c.slug}-${l}.jpg`,{type:'jpeg',quality:84})}}
 for(const c of courses)await shot(960,540,page(960,540,svg(c.slug,'width:960px;height:540px')),`/tmp/art-${c.slug}.png`,{});await b.close()})();
