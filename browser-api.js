let worker, sequence=0;
const pending=new Map();
const DOWNLOAD_TIMEOUT=300000, RUN_TIMEOUT=20000;
function report(message){globalThis.dispatchEvent(new CustomEvent('archive-runtime-status',{detail:message}));}
function arm(job,phase){
  clearTimeout(job.timer);
  const running=phase==='running';
  job.timer=setTimeout(()=>reset(running?'运行已停止：代码执行超过20秒，请检查循环。已保存的进度仍保留。':phase==='saving'?'保存进度超时，请刷新后检查最近一次存档。':'运行环境下载超时，请检查网络后重试。已保存的进度仍保留。'),running?RUN_TIMEOUT:DOWNLOAD_TIMEOUT);
}
function createWorker(){
  worker=new Worker(new URL('./worker.js?v=20261215-1',import.meta.url),{type:'module'});
  worker.onmessage=({data})=>{
    const job=pending.get(data.id);if(!job)return;
    if(data.phase||data.loading||data.running){
      arm(job,data.phase||(data.loading?'loading':'running'));
      report(data.message||(data.loading?'正在准备学习库……':'正在运行代码……'));return;
    }
    clearTimeout(job.timer);pending.delete(data.id);
    report('');
    if(data.error||data.value?.error)job.reject(Error(data.error||data.value.error));
    else job.resolve(data.value);
  };
  worker.onerror=()=>reset('运行环境加载失败，请检查网络后刷新重试。');
}
function reset(message){
  worker?.terminate();worker=null;
  for(const job of pending.values()){clearTimeout(job.timer);job.reject(Error(message));}
  pending.clear();
  report('');
}
let serialized=Promise.resolve();
const channel=('locks' in navigator)?navigator.locks:null;
export function browserApi(path,body){
  // One active tab owns this origin's progress, preventing conflicting snapshots.
  const task=()=>new Promise((resolve,reject)=>{
    if(!worker)createWorker();const id=++sequence;
    const job={resolve,reject,timer:null};
    arm(job,'loading');
    pending.set(id,job);worker.postMessage({id,path,body});
  });
  const result=serialized.catch(()=>{}).then(task);serialized=result;return result;
}
// Hold a lifetime lock: a second tab may read this notice but cannot overwrite progress.
export const tabReady=channel?new Promise(resolve=>{
  channel.request('mist-archive-web-owner',{ifAvailable:true},async lock=>{
    resolve(Boolean(lock));if(lock)await new Promise(()=>{});
  });
}):Promise.resolve(true);
