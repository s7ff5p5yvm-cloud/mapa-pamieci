/* OCR runs entirely in the browser; the screenshot is never uploaded. */
(function(root){
'use strict';
let library;
const asset=name=>new URL('./ocr/'+name,document.baseURI).href;
function loadScript(){
 if(root.Tesseract)return Promise.resolve(root.Tesseract);
 if(!library)library=new Promise((resolve,reject)=>{
  const el=document.createElement('script');el.src=asset('tesseract.min.js');el.async=true;
  el.onload=()=>root.Tesseract?resolve(root.Tesseract):reject(Error('Brak silnika OCR'));
  el.onerror=()=>{el.remove();reject(Error('Nie udało się pobrać silnika OCR.'))};
  document.head.appendChild(el);
 }).catch(e=>{library=null;throw e});
 return library
}
async function readFile(file,progress=()=>{}){
 if(!file||!file.type.startsWith('image/')||file.size>20*1024*1024)throw Error('Wybierz zrzut ekranu PNG lub JPG do 20 MB.');
 let worker, timer,expired=false;const obj=URL.createObjectURL(file);
 try{
  const img=new Image();img.src=obj;await img.decode();
  const scale=Math.min(1,1500/img.naturalWidth,2400/img.naturalHeight);
  const c=document.createElement('canvas');c.width=Math.max(1,Math.round(img.naturalWidth*scale));c.height=Math.max(1,Math.round(img.naturalHeight*scale));
  const ctx=c.getContext('2d');ctx.fillStyle='#fff';ctx.fillRect(0,0,c.width,c.height);ctx.drawImage(img,0,0,c.width,c.height);
  const tess=await loadScript();
  const operation=(async()=>{
   worker=await tess.createWorker('pol',1,{
    workerPath:asset('worker.min.js'),workerBlobURL:false,
    corePath:asset('tesseract-core-lstm.wasm.js'),
    langPath:asset('').replace(/\/$/,''),
    logger:m=>{if(!expired)progress(m.status,Math.round((m.progress||0)*100))}
   });
   if(expired){await worker.terminate();throw Error('Przekroczono czas OCR.')}
   await worker.setParameters({tessedit_pageseg_mode:6,preserve_interword_spaces:'0'});
   const result=await worker.recognize(c);return result.data.text;
  })();
  const timeout=new Promise((_,reject)=>{timer=setTimeout(()=>{expired=true;reject(Error('Odczyt trwa zbyt długo. Spróbuj przyciąć zdjęcie do jednej karty grobu.'))},100000)});
  return await Promise.race([operation,timeout]);
 }finally{clearTimeout(timer);URL.revokeObjectURL(obj);if(worker)try{await worker.terminate()}catch{}}
}
root.GraveOCR={readFile};
})(globalThis);
