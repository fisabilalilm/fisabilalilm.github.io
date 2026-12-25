(function(){"use strict";
var D=document,B=D.body;
function store(v){try{if(v){localStorage.setItem("fs_lang",v)}return localStorage.getItem("fs_lang")}catch(e){return null}}
var lang=store()==="en"?"en":"ar",box=D.getElementById("search-input"),out=D.getElementById("results"),INDEX=null;
function apply(l){lang=l;D.documentElement.lang=l;D.documentElement.dir=l==="ar"?"rtl":"ltr";B.className="lang-"+l;
  D.querySelectorAll("[data-langtoggle]").forEach(function(b){b.textContent=l==="ar"?"English":"العربية"});
  D.querySelectorAll('time[datetime]').forEach(function(n){n.textContent=(l==="ar"?"الساعة ":"at ")+new Intl.DateTimeFormat(l==="ar"?"ar-u-nu-latn":"en-GB",{hour:"numeric",minute:"2-digit",hour12:true}).format(new Date(n.dateTime))+(l==="ar"?" بتوقيتك":" your time")});
  if(box){box.placeholder=box.getAttribute("data-ph-"+l);if(box.value)run()}}
D.addEventListener("click",function(e){if(e.target.closest("[data-langtoggle]")){var l=lang==="ar"?"en":"ar";store(l);apply(l)}});
/* premiere notes disappear by themselves once the time has passed */
D.querySelectorAll("[data-until]").forEach(function(n){if(new Date(n.getAttribute("data-until"))<=new Date())n.remove()});
function norm(s){return(s||"").toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g,"").replace(/[إأآٱ]/g,"ا").replace(/[ىي]/g,"ي").replace(/ة/g,"ه").replace(/ؤ/g,"و").replace(/ئ/g,"ي").replace(/[^\p{L}\p{N}]+/gu," ").trim()}
function load(cb){if(INDEX)return cb();fetch("/search-index.json").then(function(r){return r.json()}).then(function(d){d.forEach(function(x){x.t=norm(x.ar+" "+x.en+" "+x.sa+" "+x.se);x.f=x.t+" "+norm(x.ka+" "+x.ke+" "+x.b)});INDEX=d;cb()}).catch(function(){out.textContent=lang==="ar"?"تعذّر البحث الآن.":"Search is not available right now."})}
function el(t,s,c){var n=D.createElement(t);n.textContent=s;if(c)n.className=c;n.dir="auto";return n}
function run(){var words=norm(box.value).split(" ").filter(Boolean).map(function(w){return w.length>4&&w.slice(0,2)==="ال"?w.slice(2):w});out.textContent="";if(!words.length)return;
  load(function(){out.textContent="";var hits=INDEX.map(function(x){var n=0;for(var i=0;i<words.length;i++){if(x.f.indexOf(words[i])<0)return null;if(x.t.indexOf(words[i])>=0)n++}return{x:x,n:n}}).filter(Boolean).sort(function(a,b){return b.n-a.n}).slice(0,12);
    if(!hits.length){out.appendChild(el("p",lang==="ar"?"لا نتائج. جرّب كلمة أخرى.":"No results. Try another word.","empty"));return}
    hits.forEach(function(h){var x=h.x,a=D.createElement("a"),ar=lang==="ar",sub=ar?x.sa:x.se;a.className="result";a.href=x.u;a.appendChild(el("small",ar?x.ka:x.ke));a.appendChild(el("b",ar?x.ar:x.en));if(sub)a.appendChild(el("span",sub));out.appendChild(a)})})}
if(box){var t;box.addEventListener("input",function(){clearTimeout(t);t=setTimeout(run,120)});box.closest("form").addEventListener("submit",function(e){e.preventDefault();run()})}
D.querySelectorAll("[data-seek]").forEach(function(b){b.addEventListener("click",function(){var p=D.getElementById("ytplayer");p.src="https://www.youtube-nocookie.com/embed/"+p.getAttribute("data-video")+"?rel=0&autoplay=1&start="+b.getAttribute("data-seek");p.scrollIntoView({behavior:"smooth",block:"center"})})});
apply(lang);
})();
