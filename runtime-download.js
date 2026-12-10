// Immutable runtime files may be reused after a worker restart.
const nativeFetch=globalThis.fetch.bind(globalThis);
const runtimeRoot=new URL('./runtime/',import.meta.url).href;
const mirrors=['https://cdn.jsdelivr.net/pyodide/v0.27.7/full/','https://cdn.jsdelivr.net/npm/pyodide@0.27.7/'];
const inflight=new Map();
export let onDownload=()=>{};
export function setDownloadReporter(reporter){onDownload=reporter;}
async function download(url,signal,name){
 const response=await nativeFetch(url,{signal});
 if(!response.ok)throw Error('HTTP '+response.status);
 let bytes;
 if(response.body){
  const reader=response.body.getReader(),chunks=[];let size=0,last=0;
  while(true){const {done,value}=await reader.read();if(done)break;chunks.push(value);size+=value.length;if(Date.now()-last>700){last=Date.now();onDownload(name,size);}}
  bytes=new Uint8Array(size);let offset=0;for(const chunk of chunks){bytes.set(chunk,offset);offset+=chunk.length;}
 }else bytes=await response.arrayBuffer();
 const headers=new Headers(response.headers);
 headers.delete('content-encoding');headers.delete('content-length');
 return new Response(bytes,{status:200,headers});
}
async function resource(url){
 let cache;try{cache=await caches.open('mist-runtime-0.27.7');const hit=await cache.match(url);if(hit)return hit;}catch{}
 const name=url.slice(runtimeRoot.length),controllers=[],timers=[];
 try{
  const sources=[url,...mirrors.map(root=>root+name)];
  const attempts=sources.map((source,index)=>new Promise((resolve,reject)=>{
   timers.push(setTimeout(async()=>{
    const controller=new AbortController();controllers.push(controller);
    const timeout=setTimeout(()=>controller.abort(),120000);
    try{onDownload(name,0,index>0);resolve(await download(source,controller.signal,name));}catch(error){reject(error);}finally{clearTimeout(timeout);}
   },index*10000));
  }));
  const response=await Promise.any(attempts);
  try{await cache?.put(url,response.clone());}catch{}
  return response;
 }catch{throw Error('学习运行文件下载失败，请检查网络后重试：'+name);}
 finally{timers.forEach(clearTimeout);controllers.forEach(c=>c.abort());}
}
globalThis.fetch=async(input,options)=>{
 const url=typeof input==='string'?new URL(input,globalThis.location.href).href:input instanceof URL?input.href:input.url;
 if(!url.startsWith(runtimeRoot)||options?.method&&options.method!=='GET')return nativeFetch(input,options);
 if(!inflight.has(url))inflight.set(url,resource(url).finally(()=>inflight.delete(url)));
 return (await inflight.get(url)).clone();
};
