(function(){"use strict";
var D=document,ar=D.documentElement.lang==="ar",box=D.getElementById("search-input"),out=D.getElementById("results"),INDEX=null;
/* premiere times in the visitor's own time zone; premiere notes disappear once the time has passed */
D.querySelectorAll("time[datetime]").forEach(function(n){n.textContent=(ar?"الساعة ":"at ")+new Intl.DateTimeFormat(ar?"ar-u-nu-latn":"en-GB",{hour:"numeric",minute:"2-digit",hour12:true}).format(new Date(n.dateTime))+(ar?" بتوقيتك":" your time")});
D.querySelectorAll("[data-until]").forEach(function(n){if(new Date(n.getAttribute("data-until"))<=new Date())n.remove()});
/* a video that was private when the page was made: its cover gives way to the player once the time has come */
D.querySelectorAll("[data-from]").forEach(function(n){if(new Date(n.getAttribute("data-from"))>new Date())return;var f=D.createElement("iframe");f.id=n.id;f.className=n.className;f.title=n.getAttribute("data-title");f.setAttribute("data-video",n.getAttribute("data-video"));f.allow="autoplay; encrypted-media; picture-in-picture; fullscreen";f.allowFullscreen=true;f.src="https://www.youtube-nocookie.com/embed/"+n.getAttribute("data-video")+"?rel=0";n.replaceWith(f)});
/* chapters, and links to a moment such as /topology/1/?t=267 */
function seek(t,go){var p=D.getElementById("ytplayer");if(!p||p.tagName!=="IFRAME")return;p.src="https://www.youtube-nocookie.com/embed/"+p.getAttribute("data-video")+"?rel=0&start="+t+(go?"&autoplay=1":"");if(go)p.scrollIntoView({behavior:"smooth",block:"center"})}
var t0=parseInt(new URLSearchParams(location.search).get("t"),10);if(t0>0)seek(t0,false);
D.querySelectorAll("[data-seek]").forEach(function(b){b.addEventListener("click",function(){seek(b.getAttribute("data-seek"),true)})});
/* share: the phone's own share sheet (WhatsApp, Telegram...), or copy the address */
D.querySelectorAll("[data-share]").forEach(function(b){var old=b.textContent;b.addEventListener("click",function(){var u=location.origin+location.pathname;
  if(navigator.share){navigator.share({title:b.getAttribute("data-share"),url:u}).catch(function(){})}
  else navigator.clipboard.writeText(u).then(function(){b.textContent=ar?"نُسخ الرابط":"Link copied";setTimeout(function(){b.textContent=old},2000)})})});
/* search */
function norm(s){return(s||"").toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g,"").replace(/[إأآٱ]/g,"ا").replace(/[ىي]/g,"ي").replace(/ة/g,"ه").replace(/ؤ/g,"و").replace(/ئ/g,"ي").replace(/[^\p{L}\p{N}]+/gu," ").trim()}
function load(cb){if(INDEX)return cb();fetch("/search-index.json").then(function(r){return r.json()}).then(function(d){d.forEach(function(x){x.t=norm(x.ar+" "+x.en+" "+x.sa+" "+x.se);x.f=x.t+" "+norm(x.ka+" "+x.ke+" "+x.b)});INDEX=d;cb()}).catch(function(){out.textContent=ar?"تعذّر البحث الآن.":"Search is not available right now."})}
function el(t,s,c){var n=D.createElement(t);n.textContent=s;if(c)n.className=c;n.dir="auto";return n}
function run(){var words=norm(box.value).split(" ").filter(Boolean).map(function(w){return w.length>4&&w.slice(0,2)==="ال"?w.slice(2):w});out.textContent="";if(!words.length)return;
  load(function(){out.textContent="";var hits=INDEX.map(function(x){var n=0;for(var i=0;i<words.length;i++){if(x.f.indexOf(words[i])<0)return null;if(x.t.indexOf(words[i])>=0)n+=2}return{x:x,n:n+(x.x?1:0)}}).filter(Boolean).sort(function(a,b){return b.n-a.n}).slice(0,12);
    if(!hits.length){out.appendChild(el("p",ar?"لا نتائج. جرّب كلمة أخرى.":"No results. Try another word.","empty"));return}
    hits.forEach(function(h){var x=h.x,a=D.createElement("a"),sub=ar?x.sa:x.se;a.className="result";a.href=(x.x&&!ar?"/en":"")+x.u;a.appendChild(el("small",ar?x.ka:x.ke));a.appendChild(el("b",ar?x.ar:x.en));if(sub)a.appendChild(el("span",sub));out.appendChild(a)})})}
if(box){var t;box.addEventListener("input",function(){clearTimeout(t);t=setTimeout(run,120)});box.closest("form").addEventListener("submit",function(e){e.preventDefault();run()})}
})();
