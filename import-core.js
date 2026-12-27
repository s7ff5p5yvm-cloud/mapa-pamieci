/* Local-only extraction of data explicitly copied by the user. No crawling or network calls. */
(function(root){
'use strict';
const normalize=s=>String(s??'').toLocaleLowerCase('pl').normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/ł/g,'l');
const clip=(v,n)=>String(v??'').trim().slice(0,n);
function sourceUrl(value){try{const u=new URL(String(value).trim());if(u.protocol!=='https:'||u.username||u.password||u.href.length>2048)return '';return u.href}catch{return ''}}
function coordPair(txt){
 const s=String(txt||'').trim(), m=s.match(/^([+-]?\d{1,2}(?:[.,]\d+))\s*[,;\s]\s*([+-]?\d{1,3}(?:[.,]\d+))$/);
 if(!m)return null;const lat=Number(m[1].replace(',','.')),lon=Number(m[2].replace(',','.'));return Number.isFinite(lat)&&Number.isFinite(lon)&&Math.abs(lat)<=90&&Math.abs(lon)<=180?{lat,lon}:null;
}
function mapCoords(text){
 let s=String(text||'').trim(), pair=coordPair(s);if(pair)return pair;
 if(/^geo:/i.test(s))return coordPair(s.slice(4).split(/[?;]/)[0]);
 try{let u=new URL(s);if(u.protocol!=='https:'||u.username||u.password)return null;let host=u.hostname.toLowerCase(),isMap=host==='maps.apple.com'||host==='maps.google.com'||host==='www.google.com'&&u.pathname.startsWith('/maps')||host==='www.openstreetmap.org'||host==='openstreetmap.org';if(!isMap)return null;
 if(u.searchParams.has('mlat')&&u.searchParams.has('mlon'))return coordPair(u.searchParams.get('mlat')+', '+u.searchParams.get('mlon'));
 for(const k of ['destination','daddr','q','ll','query']){let p=coordPair(u.searchParams.get(k)||'');if(p)return p}
 // Coordinates after @ or #map are viewport centres, not confirmed grave points.
 return null;
 }catch{return null}
}
function dateISO(raw){
 let s=String(raw||'').trim().replace(/\s*r\.?$/i,'');
 let m=s.match(/^(\d{4})[-./](\d{1,2})[-./](\d{1,2})$/),y,mo,d;
 if(m){[,y,mo,d]=m}else{m=s.match(/^(\d{1,2})[./-](\d{1,2})[./-](\d{4})$/);if(m){[,d,mo,y]=m}else return ''}
 let v=y+'-'+mo.padStart(2,'0')+'-'+d.padStart(2,'0');
 let date=new Date(v+'T00:00:00Z');return Number.isFinite(date.getTime())&&date.toISOString().slice(0,10)===v?v:'';
}
const LABELS={
 'imie i nazwisko':'name','nazwisko i imie':'name','osoba pochowana':'name','pochowany':'name','pochowana':'name','zmarla osoba':'name','imie':'first','nazwisko':'last',
 'data urodzenia':'birth','ur.':'birth','ur':'birth','urodzony':'birth','urodzona':'birth',
 'data smierci':'death','data zgonu':'death','zm.':'death','zm':'death','zmarl':'death','zmarla':'death',
 'cmentarz':'cemetery','nazwa cmentarza':'cemetery','nekropolia':'cemetery',
 'sektor':'sector','kwatera':'sector','kwat.':'sector','kw.':'sector','rzad':'row','rz.':'row',
 'numer grobu':'number','nr grobu':'number','grób':'number','grob':'number','miejsce':'number','numer miejsca':'number','nr miejsca':'number',
 'wspolrzedne gps':'gps','wspolrzedne':'gps','gps':'gps','latitude':'lat','longitude':'lon','szerokosc geograficzna':'lat','dlugosc geograficzna':'lon',
 'adres grobu':'location','lokalizacja grobu':'location'
};
const knownLabel=v=>LABELS[normalize(v).replace(/[:：]+$/,'').trim()];
function splitLabel(line){
 let m=line.match(/^([^:：]{1,45})[:：]\s*(.*)$/);if(m&&knownLabel(m[1]))return [knownLabel(m[1]),m[2]];
 const key=knownLabel(line);if(key)return [key,''];m=line.match(/^(ur\.?|zm\.?|data urodzenia|data śmierci|data zgonu)\s+(\d{1,4}[-./]\d{1,2}[-./]\d{1,4})$/iu);return m?[knownLabel(m[1]),m[2]]:null;
}
function parse(text, options={}){
 const lines=String(text||'').slice(0,20000).replace(/\r/g,'').split('\n').map(s=>s.trim()).filter(Boolean);
 const vals={}, warnings=[], found=new Set();
 const p={name:'',birth:'',death:''}, people=[];
 let pending=null;
 function set(k,v){if(!v)return;if(vals[k]===undefined)vals[k]=v;else if(vals[k]!==v)warnings.push('Wiele wartości pola '+k+' — zweryfikuj wynik.');}
 for(let i=0;i<lines.length;i++){
   let l=lines[i], label=splitLabel(l);
   if(label&&!((label[0]==='sector'||label[0]==='row'||label[0]==='number')&&/(?:·|\||\brząd\b|\bnr grobu\b|\bgrób\b|\bmiejsce\b)/iu.test(label[1]))){if(pending)pending=null;const [k,v]=label;if(v)set(k,v);else pending=k;continue}
   if(pending&&!/^https?:\/\//i.test(l)){set(pending,l);pending=null;continue}
   pending=null;
   // Labelled inline sector, row and grave number from public result cards.
   let parts=[['sector',/(?:^|[\s·|,])(?:sektor|kwatera|kwat\.)\s*[:=]?\s*([\p{L}\p{N}/-]+)/iu],['row',/(?:^|[\s·|,])(?:rząd|rzad|rz\.)\s*[:=]?\s*([\p{L}\p{N}/-]+)/iu],['number',/(?:^|[\s·|,])(?:nr\.?\s*grobu|numer\s+grobu|grób|grob|miejsce)\s*[:=]?\s*([\p{L}\p{N}/-]+)/iu]];
   for(const [k,re] of parts){let m=l.match(re);if(m)set(k,m[1])}
   // Cemetery title when it looks like a standalone name, not a menu item.
   if(!vals.cemetery&&/^cmentarz(?:e)?\s+\S/i.test(l)&&l.length<180&&!/(?:wybierz|wyszukaj|cmentarz w Polsce|cmentarzach|cmentarze w Polsce|lokalizator)/i.test(l))set('cemetery',l);
   // Tab-delimited person row with exactly two full dates, common on grave cards.
   const cols=l.split(/\t+|\s*\|\s*/).map(s=>s.trim()).filter(Boolean);
   if(cols.length>=3&&cols.length<=4){const a=dateISO(cols.at(-2)),b=dateISO(cols.at(-1));if(a&&b&&a<=b){const n=cols.slice(0,-2).join(' ');if(/^[\p{L}][\p{L}\p{M} .'-]{2,179}$/u.test(n)&&people.length<30){people.push({name:n,birth:a,death:b})}}}
 }
 p.name=clip(vals.name||[vals.first,vals.last].filter(Boolean).join(' ')||options.name,180);
 p.birth=dateISO(vals.birth);p.death=dateISO(vals.death);
 if(vals.birth&&!p.birth)warnings.push('Nie rozpoznano pełnej daty urodzenia.');
 if(vals.death&&!p.death)warnings.push('Nie rozpoznano pełnej daty śmierci.');
 if(p.birth&&p.death&&p.birth>p.death){p.birth=p.death='';warnings.push('Daty są sprzeczne — pozostawiono puste.')}
 if(p.name&&!people.some(x=>normalize(x.name)===normalize(p.name))){people.unshift(p)}
 if(!people.length){people.push(p)}
 if(vals.location&&!vals.sector&&!vals.row&&!vals.number){
   const parts=vals.location.replace(/\s*[·|,]\s*/g,' ').trim().split(/\s+/);
   if(parts.length===3&&parts.every(v=>/^[\p{L}\p{N}/-]{1,30}$/u.test(v))&&parts.some(v=>/\d/.test(v))){
      [vals.sector,vals.row,vals.number]=parts;warnings.push('Odczytano adres grobu jako sektor / rząd / numer — sprawdź kolejność w źródle.');
   }else warnings.push('Adres grobu złożony — wpisz sektor, rząd i numer po sprawdzeniu.');
 }
 let coords=vals.gps?mapCoords(vals.gps):null;
 if(!coords&&vals.lat&&vals.lon)coords=coordPair(vals.lat+', '+vals.lon);
 if(!coords&&options.mapLink)coords=mapCoords(options.mapLink);
 let source=sourceUrl(options.source)||'';
 if(!source)for(const l of lines){const v=sourceUrl(l);if(v&&!/google\.com\/maps|maps\.apple\.com|openstreetmap\.org/.test(v)){source=v;break}}
 if(!coords&&options.mapLink)warnings.push('Link nie zawiera jednoznacznych współrzędnych celu.');
 if(coords)warnings.push('Sprawdź, czy współrzędne wskazują grób, a nie bramę lub środek cmentarza.');
 return {people:people.slice(0,30),cemetery:clip(vals.cemetery,180),sector:clip(vals.sector,50),row:clip(vals.row,50),number:clip(vals.number,50),lat:coords?.lat??null,lon:coords?.lon??null,accuracy:null,sourceUrl:source,notes:vals.location?clip('Adres w źródle: '+vals.location,4000):'',warnings:[...new Set(warnings)]};
}
// Recognize ZCK cards, including the unlabelled date range below the person's name.
function cards(text,options={}){
 const lines=String(text||'').slice(0,20000).replace(/\r/g,'').split('\n').map(l=>l.trim()).filter(Boolean);
 const result=[];const dateRE=/\d{1,2}[.\/-]\d{1,2}[.\/-]\d{4}|\d{4}[-./]\d{1,2}[-./]\d{1,2}/g;
 const nameRE=/^[\p{L}][\p{L}\p{M} .'-]{2,179}$/u;
 const positions=[];
 for(let i=1;i<lines.length;i++){
  const dates=[...lines[i].matchAll(dateRE)].map(m=>dateISO(m[0])).filter(Boolean);
  if(!dates.length||dates.length>2||!/^\s*\(?\s*\d/.test(lines[i])||!nameRE.test(lines[i-1])||!lines[i-1].includes(' '))continue;
  const n=lines[i-1];if(/(?:szukaj|cmentarz|pochowani|zarząd|komunalnych|pokaż|miejsce|kwatera|nieznan)/iu.test(n))continue;
  positions.push({i,name:n,dates});
 }
 for(let a=0;a<positions.length;a++){
  const {i,name,dates}=positions[a], end=a+1<positions.length?positions[a+1].i-1:lines.length;
  const section=lines.slice(i+1,end);const location=section.filter(l=>/^(?:kwatera|sektor|rząd|rzad|miejsce|numer grobu|nr grobu)\b/iu.test(l));
  if(!location.length)continue;
  const textLines=['Imię i nazwisko: '+(options.name&&normalize(name)===normalize(options.name)?options.name:name),...(dates.length===2?['Data urodzenia: '+dates[0],'Data śmierci: '+dates[1]]:['Data śmierci: '+dates[0]]),...location];
  if(options.cemetery)textLines.push('Cmentarz: '+options.cemetery);
  const r=parse(textLines.join('\n'),options);
  if(r.sector||r.row||r.number)result.push({record:r,text:textLines.join('\n')});
 }
 return result;
}
root.GraveImport={parse,cards,dateISO,mapCoords,sourceUrl};
if(typeof module!=='undefined'&&module.exports)module.exports=root.GraveImport;
})(typeof globalThis!=='undefined'?globalThis:this);
