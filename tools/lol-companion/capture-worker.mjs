import {spawn} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {join} from 'node:path';
// A hung OCR cycle must not stall the whole capture loop: one failed attempt already
// blocked 12 seconds of a real match (no augment or chat reads during that window).
export function createAugmentCaptureWorker({spawnImpl=spawn,timeoutMs=15000,stateDir}={}){
 let child=null,pending=null,buffer='',closed=false;
 const reset=error=>{const owned=child;child=null;buffer='';if(pending){const request=pending;pending=null;clearTimeout(request.timer);request.signal?.removeEventListener('abort',request.abort);request.reject(error);}owned?.kill();};
 function start(){
  const powershell=join(process.env.SystemRoot??'C:/Windows','System32/WindowsPowerShell/v1.0/powershell.exe');
  const args=['-NoProfile','-ExecutionPolicy','Bypass','-File',fileURLToPath(new URL('./capture-augments.ps1',import.meta.url)),'-Worker'];
  // 云端补识别要从状态目录读侧车图（vision-strip.jpg / vision-chat.jpg），所以把目录传进去。
  if(stateDir)args.push('-StateDir',stateDir);
  const owned=spawnImpl(powershell,args,{windowsHide:true,stdio:['pipe','pipe','ignore']});child=owned;
  owned.stdin.on('error',()=>{if(child===owned)reset(Error('Capture worker unavailable'));});
  owned.on('error',()=>{if(child===owned)reset(Error('Capture worker unavailable'));});
  owned.on('exit',()=>{if(child===owned)reset(Error('Capture worker exited'));});
  owned.stdout.setEncoding('utf8');owned.stdout.on('data',chunk=>{
   if(child!==owned)return;buffer+=chunk;
   if(buffer.length>256*1024){reset(Error('Capture result too large'));return;}
   const end=buffer.indexOf('\n');if(end<0)return;
   const line=buffer.slice(0,end).trim();buffer=buffer.slice(end+1);if(!pending)return;
   try{const value=JSON.parse(line),request=pending;pending=null;clearTimeout(request.timer);request.signal?.removeEventListener('abort',request.abort);request.resolve(value);}catch{reset(Error('Invalid capture result'));}
  });
 }
 return {capture(signal,{focus='full'}={}){
  if(!['full','titles'].includes(focus))return Promise.reject(Error('Invalid capture focus'));
  if(closed||signal?.aborted)return Promise.reject(Error('Capture stopped'));
  if(pending)return Promise.reject(Error('Capture already in progress'));
  if(!child)start();
  return new Promise((resolve,reject)=>{
   const abort=()=>reset(Error('Capture stopped'));
   pending={resolve,reject,signal,abort,timer:setTimeout(()=>reset(Error('Capture timeout')),timeoutMs)};
   signal?.addEventListener('abort',abort,{once:true});child.stdin.write(focus==='titles'?'capture:titles\n':'capture\n');
  });
 },close(){closed=true;reset(Error('Capture stopped'));}};
}
