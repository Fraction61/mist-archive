let worker, sequence=0;
const pending=new Map();
function createWorker(){
  worker=new Worker(new URL('./worker.js',import.meta.url),{type:'module'});
  worker.onmessage=({data})=>{
    const job=pending.get(data.id);if(!job)return;
    if(data.loading||data.running){
      clearTimeout(job.timer);job.timer=setTimeout(()=>reset(data.loading?'学习库下载超时，请检查网络后重试。':'运行已停止：超过20秒，请检查循环。已保存的进度仍保留。'),data.loading?180000:20000);return;
    }
    clearTimeout(job.timer);pending.delete(data.id);
    if(data.error||data.value?.error)job.reject(Error(data.error||data.value.error));
    else job.resolve(data.value);
  };
  worker.onerror=()=>reset('运行环境加载失败，请检查网络后刷新重试。');
}
function reset(message){
  worker?.terminate();worker=null;
  for(const job of pending.values()){clearTimeout(job.timer);job.reject(Error(message));}
  pending.clear();
}
let serialized=Promise.resolve();
const channel=('locks' in navigator)?navigator.locks:null;
export function browserApi(path,body){
  // One active tab owns this origin's progress, preventing conflicting snapshots.
  const task=()=>new Promise((resolve,reject)=>{
    if(!worker)createWorker();const id=++sequence;
    const timer=setTimeout(()=>reset(path==='grade'?'运行已停止：超过时间限制，请检查循环或减少计算；已保存的进度仍保留。':'加载超时，请检查网络并重试。'),path==='grade'?20000:180000);
    pending.set(id,{resolve,reject,timer});worker.postMessage({id,path,body});
  });
  const result=serialized.catch(()=>{}).then(task);serialized=result;return result;
}
// Hold a lifetime lock: a second tab may read this notice but cannot overwrite progress.
export const tabReady=channel?new Promise(resolve=>{
  channel.request('mist-archive-web-owner',{ifAvailable:true},async lock=>{
    resolve(Boolean(lock));if(lock)await new Promise(()=>{});
  });
}):Promise.resolve(true);
