import sys
p='/home/user/cm/web/index.html';s=open(p).read()
def rep(a,b,n=1):
    global s
    c=s.count(a)
    assert c==n,(c,a[:80])
    s=s.replace(a,b)

# ---- head: manifest and home screen icon
rep('<link rel="preconnect" href="https://fonts.googleapis.com">',
 '<link rel="manifest" href="manifest.webmanifest">\n<link rel="apple-touch-icon" href="icon-192.png">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n<link rel="preconnect" href="https://fonts.googleapis.com">')

# ---- CSS
rep('#fab button.on{color:#4aa3ff!important}',
 '#fab button.on{color:#4aa3ff!important}\n#fab button.follow{background:#2f7bff!important;color:#fff!important;border-color:#2f7bff!important}\n'
 '#where{margin-top:8px;font-size:13.5px;line-height:1.3;display:flex;gap:8px;align-items:center;background:#16231e;border:1px solid var(--line);border-radius:10px;padding:7px 10px}\n'
 '#where[hidden]{display:none}\n#where .dot{flex:none}\n#where b{font-weight:600}\n#where .acc{color:var(--mute);white-space:nowrap;margin-left:auto}\n'
 '.star{width:22px;height:22px;display:grid;place-items:center;font-size:15px;line-height:1;color:#1a1200;background:var(--sel);border:1.5px solid #1a1200;border-radius:50%;box-shadow:0 1px 4px rgba(0,0,0,.5)}\n'
 '.btn[aria-pressed=true]{background:#3a3214;border-color:var(--sel);color:var(--sel)}\n'
 '.where-here{margin:8px 0;padding:8px 10px;border-radius:10px;background:#16231e;border:1px solid var(--line);font-size:14px}\n'
 '.leaflet-pane.leaflet-shade-pane{mix-blend-mode:multiply}')

# ---- header: where-am-I line
rep('  <ul id="sugg" role="listbox" aria-label="Search results" hidden></ul>\n </div>',
 '  <ul id="sugg" role="listbox" aria-label="Search results" hidden></ul>\n  <div id="where" role="status" aria-live="polite" hidden></div>\n </div>')

# ---- About tips
rep('<p><b>Tips.</b> Press <kbd>/</kbd> to search.',
 '<p><b>In the woods.</b> Tap the location button to follow your position. The box under the search says whether you are on mapped public land. Tap it again to recenter, and once more to stop. Once you have opened the map, the satellite view, heat map and places you have looked at keep working with no cell signal. On a phone you can add the page to your home screen.</p>\n'
 '    <p><b>Saving spots.</b> Right-click the map, or press and hold on a phone, to drop a pin and see what is there. Tap Save on any place, patch or pin to keep it in the Saved list. Saved spots stay in this browser on this device.</p>\n'
 '    <p><b>Tips.</b> Press <kbd>/</kbd> to search.')
rep('topographic map from USGS The National Map;','topographic map and hill shading from USGS The National Map;')

# ---- panes: hill shading layer
rep("pane('sat',200);const nysPane=pane('nys',210);",
 "pane('sat',200);const nysPane=pane('nys',210);pane('shade',215);")
rep("const BASES={",
 "// Hill shading from USGS The National Map, multiplied over the background so slopes and valleys stand out.\n"
 "const shade=L.tileLayer('https://basemap.nationalmap.gov/arcgis/rest/services/USGSShadedReliefOnly/MapServer/tile/{z}/{y}/{x}',{pane:'shade',opacity:.55,maxZoom:18,maxNativeZoom:16,bounds:B.pad(.3),attribution:'USGS The National Map'});\n"
 "const BASES={")
rep("const want={patches:true,heat:true,land:true,trails:true,parking:true,roads:true};",
 "const want={patches:true,heat:true,land:true,trails:true,parking:true,roads:true,shade:false,saved:true};")
rep("function gate(){const z=map.getZoom(),w=want;\n show(heat,w.heat);",
 "function gate(){const z=map.getZoom(),w=want;\n show(heat,w.heat);show(shade,w.shade);show(ly.saved,w.saved);")
rep("const TOG=[['patches','Likely conifer patches'],['heat','Conifer heat map'],['land','Public land and names'],['trails','Trails'],['parking','Parking'],['roads','Roads and towns']];\n$('#toggles').innerHTML=TOG.map(([k,t])=>`<label class=\"tog\"><input type=\"checkbox\" data-w=\"${k}\" checked>${t}</label>`).join('');",
 "const TOG=[['patches','Likely conifer patches'],['heat','Conifer heat map'],['land','Public land and names'],['trails','Trails'],['parking','Parking'],['roads','Roads and towns'],['saved','Your saved spots'],['shade','Hill shading']];\n$('#toggles').innerHTML=TOG.map(([k,t])=>`<label class=\"tog\"><input type=\"checkbox\" data-w=\"${k}\"${want[k]?' checked':''}>${t}</label>`).join('');")

# ---- hover names on desktop
rep("ly.land=L.geoJSON(land,{style:landStyle,onEachFeature:(f,l)=>{LANDL[f.properties.id]=l;l.on('click',()=>{hit();select({k:'land',id:f.properties.id},{nofly:true})})}});",
 "ly.land=L.geoJSON(land,{style:landStyle,onEachFeature:(f,l)=>{LANDL[f.properties.id]=l;l.on('click',()=>{hit();select({k:'land',id:f.properties.id},{nofly:true})});if(hover)l.bindTooltip(()=>esc(f.properties.name),{sticky:true,direction:'top',offset:[0,-8]})}});")
rep("m.ac=p[2];m.on('click',()=>{hit();select({k:'patch',id:i},{nofly:true})});return m}));",
 "m.ac=p[2];m.on('click',()=>{hit();select({k:'patch',id:i},{nofly:true})});if(hover)m.bindTooltip(()=>patchTip(i),{direction:'top',offset:[0,-6]});return m}));")
rep("patchpoly(d){ly.polyF=d.features;ly.poly=L.geoJSON(d,{style:polyStyle,onEachFeature:(f,l)=>l.on('click',()=>{hit();select({k:'patch',id:f.properties.i})})})}",
 "patchpoly(d){ly.polyF=d.features;ly.poly=L.geoJSON(d,{style:polyStyle,onEachFeature:(f,l)=>{l.on('click',()=>{hit();select({k:'patch',id:f.properties.i})});if(hover)l.bindTooltip(()=>patchTip(f.properties.i),{sticky:true,direction:'top',offset:[0,-8]})}})}")
rep("const SIG=['Weak signal','Good signal','Strong signal'];",
 "const SIG=['Weak signal','Good signal','Strong signal'];\nconst hover=matchMedia('(hover:hover) and (pointer:fine)').matches;")
rep("/* ---------- selection and cards ---------- */",
 "const patchTip=i=>{const x=PT[i];return `<b>${acres(x[2])} acres</b> of likely evergreens<br><span style=\"color:var(--mute)\">${esc(SIG[x[3]])} · parking ${mi(x[5])}</span>`};\n"
 "/* ---------- saved spots (kept in this browser) ---------- */\n"
 "const SV={get(){try{const a=JSON.parse(localStorage.getItem('tf-saved')||'[]');return Array.isArray(a)?a.filter(o=>o&&o.sel&&isFinite(o.lat)&&isFinite(o.lon)):[]}catch(e){return[]}},set(a){try{localStorage.setItem('tf-saved',JSON.stringify(a))}catch(e){toast('This browser would not save it')}}};\n"
 "const selKey=s=>s.k==='geo'?`geo:${(+s.lat).toFixed(5)},${(+s.lon).toFixed(5)}`:`${s.k}:${s.id}`;\n"
 "function selInfo(s){\n"
 " if(s.k==='land'){const p=LAND[s.id].properties;return{name:p.name,sub:CAT[p.cat].label,lat:p.ly,lon:p.lx}}\n"
 " if(s.k==='patch'){const x=PT[s.id];return{name:`${acres(x[2])} acre conifer patch`,sub:'in '+LAND[x[4]].properties.name,lat:x[0],lon:x[1]}}\n"
 " if(s.k==='park'){const p=PARK[s.id],l=nearLands(p.lat,p.lon,1)[0];return{name:p.name||'Parking area',sub:l?'by '+LAND[l.i].properties.name:'Parking',lat:p.lat,lon:p.lon}}\n"
 " if(s.k==='town'){const t=TOWNS[s.id];return{name:t.name,sub:'Town',lat:t.lat,lon:t.lon}}\n"
 " if(s.k==='trail'&&typeof s.id==='number'){const t=TRS[s.id];return{name:t.name,sub:TK[t.kind]||'Trail',lat:(t.s+t.n)/2,lon:(t.w+t.e)/2}}\n"
 " if(s.k==='geo'){const t=nearTown(s.lat,s.lon);return{name:s.name&&s.name!=='Dropped pin'?s.name:'Pin'+(t?' near '+t.name:''),sub:`${(+s.lat).toFixed(5)}, ${(+s.lon).toFixed(5)}`,lat:+s.lat,lon:+s.lon}}\n"
 " return null}\n"
 "const isSaved=s=>!!s&&SV.get().some(o=>o.key===selKey(s));\n"
 "function toggleSave(){const s=S.sel;if(!s)return;const a=SV.get(),k=selKey(s),j=a.findIndex(o=>o.key===k);\n"
 " if(j>=0){a.splice(j,1);toast('Removed from saved')}else{const inf=selInfo(s);if(!inf)return;const sel=s.k==='geo'?{k:'geo',lat:+(+s.lat).toFixed(5),lon:+(+s.lon).toFixed(5),name:inf.name}:{k:s.k,id:s.id};a.unshift(Object.assign({key:k,sel,t:Date.now()},inf));toast('Saved. Find it under Saved in the list.')}\n"
 " SV.set(a);drawSaved();buildChips();renderCard()}\n"
 "const starIcon=L.divIcon({className:'',html:'<div class=\"star\">★</div>',iconSize:[22,22],iconAnchor:[11,11]});\n"
 "function drawSaved(){if(!ly.saved)ly.saved=L.layerGroup();ly.saved.clearLayers();for(const o of SV.get()){const m=L.marker([o.lat,o.lon],{icon:starIcon,title:o.name,alt:'Saved spot',keyboard:false,zIndexOffset:500});m.on('click',()=>{hit();select(o.sel,{nofly:true})});ly.saved.addLayer(m)}gate()}\n"
 "/* ---------- selection and cards ---------- */")

# ---- card: save button on every card, and a richer pin card
rep('<button class="btn" data-act="zoom">Zoom to</button><button class="btn" data-act="share">Share</button></div>\n  ${pts.length?',
 '<button class="btn" data-act="zoom">Zoom to</button>${saveBtn()}<button class="btn" data-act="share">Share</button></div>\n  ${pts.length?')
rep('<a class="btn" href="${gmaps(x[0],x[1])}" target="_blank" rel="noopener">To this spot</a><button class="btn" data-act="share">Share</button></div>',
 '<a class="btn" href="${gmaps(x[0],x[1])}" target="_blank" rel="noopener">To this spot</a>${saveBtn()}<button class="btn" data-act="share">Share</button></div>')
rep('<button class="btn" data-act="zoom">Zoom to</button><button class="btn" data-act="share">Share</button></div>\n  ${pk.i>=0?',
 '<button class="btn" data-act="zoom">Zoom to</button>${typeof s.id===\'number\'?saveBtn():\'\'}<button class="btn" data-act="share">Share</button></div>\n  ${pk.i>=0?')
rep('target="_blank" rel="noopener">Directions</a><button class="btn" data-act="share">Share</button></div>',
 'target="_blank" rel="noopener">Directions</a>${saveBtn()}<button class="btn" data-act="share">Share</button></div>')
old_geo='''  h+=`<div class="kick">${s.k==='town'?esc(IDX.find(e=>e.k==='town'&&e.id===s.id)?.sub||'Place'):'Place'}</div><h2>${esc(t.name)}</h2>${s.sub?`<div class="sub">${esc(s.sub)}</div>`:''}
  <h3>Nearest good-sized patches'''
new_geo='''  const isPin=s.k==='geo'&&(s.name==='Dropped pin'||/^-?\\d+\\.\\d+, -?\\d+\\.\\d+$/.test(s.name||'')),hereL=s.k==='geo'?landAt(lat,lon):null,nt=isPin?nearTown(lat,lon):null;
  h+=`<div class="kick">${s.k==='town'?esc(IDX.find(e=>e.k==='town'&&e.id===s.id)?.sub||'Place'):isPin?'Dropped pin':'Place'}</div><h2>${esc(isPin?(nt?'Near '+nt.name:'Dropped pin'):t.name)}</h2>${s.sub?`<div class="sub">${esc(s.sub)}</div>`:''}
  ${s.k==='geo'?`<div class="where-here">${hereL!=null?`<span class="dot" style="border-color:${CAT[LAND[hereL].properties.cat].hex};margin-right:7px"></span>On <a href="#" data-go="land:${hereL}">${esc(LAND[hereL].properties.name)}</a>. ${esc(CAT[LAND[hereL].properties.cat].rule)}.`:'Not on mapped public land.'}</div>
  <div class="acts"><a class="btn pri" href="${gmaps(lat,lon)}" target="_blank" rel="noopener">Directions here</a>${saveBtn()}<button class="btn" data-act="share">Share</button></div>
  <div class="coords">${(+lat).toFixed(5)}, ${(+lon).toFixed(5)} · <a href="#" data-act="copyll">Copy</a></div>`:''}
  <h3>Nearest good-sized patches'''
rep(old_geo,new_geo)
rep('''  <div class="acts"><button class="btn" data-act="share">Share</button></div>`}
 c.innerHTML=h;''','''  ${s.k==='town'?`<div class="acts">${saveBtn()}<button class="btn" data-act="share">Share</button></div>`:''}`}
 c.innerHTML=h;''')
rep("function renderCard(){",
 "const saveBtn=()=>{const on=isSaved(S.sel);return `<button class=\"btn\" data-act=\"save\" aria-pressed=\"${on}\">${on?'★ Saved':'☆ Save'}</button>`};\n"
 "function landAt(lat,lon){let best=null,ba=1e18;LAND.forEach((f,i)=>{const b=f.properties.bb;if(lat<b[1]||lat>b[3]||lon<b[0]||lon>b[2])return;if(inside(i,lat,lon)&&f.properties.ha<ba){ba=f.properties.ha;best=i}});return best}\n"
 "function renderCard(){")
rep(" else if(act==='share'){share()}",
 " else if(act==='share'){share()}\n else if(act==='save'){toggleSave()}\n else if(act==='copyll'){ev.preventDefault();const s=S.sel,t=`${(+s.lat).toFixed(5)}, ${(+s.lon).toFixed(5)}`;navigator.clipboard?.writeText(t).then(()=>toast('Copied '+t),()=>prompt('Copy',t))}")

# ---- list: saved rows
rep("const CHIPS=[['all','All'],['national','Permit cutting'],['state','State forests and parks'],['local','County and town'],['other','Conservation land']];\nfunction buildChips(){const el=$('#chips');el.innerHTML=CHIPS.map(([k,t])=>`<button type=\"button\" data-k=\"${k}\" aria-pressed=\"${S.cat===k}\">${t}</button>`).join('')}",
 "const CHIPS=[['all','All'],['national','Permit cutting'],['state','State forests and parks'],['local','County and town'],['other','Conservation land']];\nfunction buildChips(){const n=SV.get().length;if(!n&&S.cat==='saved')S.cat='all';const el=$('#chips');el.innerHTML=(n?[['saved',`★ Saved (${n})`]]:[]).concat(CHIPS).map(([k,t])=>`<button type=\"button\" data-k=\"${k}\" aria-pressed=\"${S.cat===k}\">${t}</button>`).join('')}")
rep("function renderList(){$('#sort').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.s===S.sort));",
 "function renderList(){$('#sort').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.s===S.sort));\n"
 " if(S.cat==='saved'){let org=S.origin;if(!org){const c=viewCenter();org=[c.lat,c.lng]}const a=SV.get().map(o=>Object.assign({d:km(org[0],org[1],o.lat,o.lon)},o));if(S.sort==='near')a.sort((x,y)=>x.d-y.d);\n"
 "  $('#count').textContent=`${a.length} saved spot${a.length===1?'':'s'}`+(S.sort==='near'?(S.origin?` near ${S.originName||'you'}`:' near the map center'):'');\n"
 "  $('#list').innerHTML=a.map(o=>`<button class=\"row\" type=\"button\" data-sv=\"${esc(o.key)}\"><span class=\"n\">★ ${esc(o.name)}</span><span class=\"a\"></span><span class=\"t\">${esc(o.sub||'')}</span><span class=\"d\">${mi(o.d)}</span></button>`).join('')||'<p class=\"mute\">Nothing saved yet.</p>';return}")
rep("$('#body').addEventListener('click',ev=>{const g=ev.target.closest('[data-go]'),a=ev.target.closest('[data-act]');",
 "$('#body').addEventListener('click',ev=>{const g=ev.target.closest('[data-go]'),a=ev.target.closest('[data-act]'),sv=ev.target.closest('[data-sv]');\n if(sv){const o=SV.get().find(x=>x.key===sv.dataset.sv);if(o)select(o.sel);return}")

# ---- location: follow mode with accuracy circle and a "where am I" line
old_loc_start="$('#b-loc').onclick=()=>{if(!navigator.geolocation){toast('Your browser does not share location');return}"
i0=s.index(old_loc_start);i1=s.index("map.on('click',()=>{if(Date.now()-hitAt<300)return;",i0)
s=s[:i0]+r'''let watchId=null,accC=null,follow=false,firstFix=true,lastFix=null;
const locBtn=(lab)=>{$('#b-loc').setAttribute('aria-label',lab);$('#b-loc').title=lab};
function stopTrack(){if(watchId!=null)navigator.geolocation.clearWatch(watchId);watchId=null;follow=false;lastFix=null;
 if(meM){map.removeLayer(meM);meM=null}if(accC){map.removeLayer(accC);accC=null}
 $('#b-loc').classList.remove('on','follow');locBtn('Show my location');$('#where').hidden=true;setTimeout(()=>{sizes();setSheet()},0)}
function setFollow(on){follow=on;$('#b-loc').classList.toggle('follow',on);locBtn(on?'Stop showing my location':'Center on my location')}
function panToMe(ll,z){const p=pad(),off=p.paddingTopLeft.subtract(p.paddingBottomRight).divideBy(2),zz=z??map.getZoom(),c=map.unproject(map.project(ll,zz).subtract(off),zz);
 if(z!=null&&!calm)map.flyTo(c,zz,{duration:.7});else map.panTo(c,{animate:!calm,duration:.5})}
function where(la,lo,acc){const i=landAt(la,lo),el=$('#where');let h;
 if(i!=null){const p=LAND[i].properties,c=CAT[p.cat];h=`<span class="dot" style="border-color:${c.hex}"></span><span>You are on <b>${esc(p.name)}</b></span>`}
 else{const n=nearLands(la,lo,1)[0];h=`<span class="dot" style="border-color:#9aa6a0;border-style:dashed"></span><span>Not on mapped public land${n?`. <b>${esc(LAND[n.i].properties.name)}</b> is ${mi(n.d)} away`:''}</span>`}
 if(acc>60)h+=`<span class="acc">within ${acc>1600?mi(acc/1000):Math.round(acc*3.281/10)*10+' ft'}</span>`;
 const wasHidden=el.hidden;el.innerHTML=h;el.hidden=false;if(wasHidden)setTimeout(()=>{sizes();setSheet()},0)}
function onFix(p){const la=p.coords.latitude,lo=p.coords.longitude,acc=p.coords.accuracy||0,ll=L.latLng(la,lo);lastFix=ll;
 if(!meM){meM=L.marker(ll,{icon:L.divIcon({className:'',html:'<div class="me"></div>',iconSize:[18,18]}),keyboard:false,interactive:false,zIndexOffset:1000}).addTo(map);
  accC=L.circle(ll,{radius:acc,renderer:hlR,color:'#2f7bff',weight:1,opacity:.6,fillColor:'#2f7bff',fillOpacity:.1,interactive:false}).addTo(map)}
 else{meM.setLatLng(ll);accC.setLatLng(ll).setRadius(acc)}
 S.origin=[la,lo];S.originName='you';
 const inArea=B.pad(0.2).contains(ll);
 if(firstFix){firstFix=false;toast('');$('#b-loc').classList.add('on');S.sort='near';
  if(inArea){setFollow(true);panToMe(ll,Math.max(map.getZoom(),13.5))}else{setFollow(false);toast('You are outside the mapped area. Places are sorted by distance from you.',4000)}
  if(!S.sel){renderList();setTab('places')}}
 else if(follow&&inArea&&!map.getBounds().pad(-.25).contains(ll))panToMe(ll);
 else if(follow&&inArea)panToMe(ll);
 if(inArea&&LAND.length)where(la,lo,acc);else $('#where').hidden=true}
$('#b-loc').onclick=()=>{
 if(watchId!=null){if(!follow&&lastFix){setFollow(true);panToMe(lastFix,Math.max(map.getZoom(),14));return}stopTrack();toast('Stopped showing your location');return}
 if(!navigator.geolocation){toast('Your browser does not share location');return}
 toast('Finding you…',0);firstFix=true;let got=false;
 const fail=m=>{clearTimeout(tm);if(got)return;got=true;stopTrack();toast(m,4000)};
 const tm=setTimeout(()=>fail('Could not find your location. Check that location is allowed for this page.'),20000);
 watchId=navigator.geolocation.watchPosition(p=>{if(watchId==null)return;clearTimeout(tm);got=true;onFix(p)},
  e=>{if(e.code===1){got=false;fail('Location is turned off for this page')}else if(!got)fail('Could not find your location')},
  {enableHighAccuracy:true,timeout:15000,maximumAge:5000});
 locBtn('Finding your location')};
map.on('dragstart',()=>{if(follow)setFollow(false)});
// Right-click, or press and hold on a phone, to drop a pin and see what is there.
map.on('contextmenu',e=>{hit();select({k:'geo',lat:e.latlng.lat,lon:e.latlng.lng,name:'Dropped pin'},{nofly:true})});
'''+s[i1:]

# geo pins dropped by hand keep their name in the share link
rep("o.sel=g[0]==='geo'?{k:'geo',lat:+g[1],lon:+g[2],name:`${(+g[1]).toFixed(5)}, ${(+g[2]).toFixed(5)}`}:{k:g[0],id:+g[1]}",
    "o.sel=g[0]==='geo'?{k:'geo',lat:+g[1],lon:+g[2],name:'Dropped pin'}:{k:g[0],id:+g[1]}")

# ---- start: saved markers, offline support
rep(" buildIndex();makeLabels();gate();restyle();drawLabels();renderList();toast('');hashOK=true;",
    " buildIndex();makeLabels();drawSaved();buildChips();gate();restyle();drawLabels();renderList();toast('');hashOK=true;")
rep("setSheet('peek');\nif(HASH.z)",
    "if('serviceWorker' in navigator&&location.protocol==='https:')navigator.serviceWorker.register('sw.js').catch(()=>{});\nsetSheet('peek');\nif(HASH.z)")
open(p,'w').write(s);print('ok',len(s))
