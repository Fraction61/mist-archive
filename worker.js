import {setDownloadReporter} from './runtime-download.js?v=20261215-1';
let py, ready, chain=Promise.resolve();
let activeId;
setDownloadReporter((name,bytes,backup)=>postMessage({id:activeId,phase:'loading',message:backup?'下载较慢，正在尝试备用下载源……':'正在下载运行文件 '+name+(bytes?' · 已收到 '+(bytes/1048576).toFixed(1)+' MB':'……')}));
async function runtimeModule(name){
 const response=await fetch(new URL('./runtime/'+name,import.meta.url));
 const url=URL.createObjectURL(new Blob([await response.text()],{type:'text/javascript'}));
 try{return await import(url);}finally{URL.revokeObjectURL(url);}
}
async function initialize() {
  const [{loadPyodide}]=await Promise.all([runtimeModule('pyodide.mjs'),runtimeModule('pyodide.asm.js')]);
  py=await loadPyodide({indexURL:new URL('./runtime/',import.meta.url).href});
  await py.loadPackage(['sqlite3']);
  py.FS.mkdirTree('/data');py.FS.mount(py.FS.filesystems.IDBFS,{},'/data');
  await new Promise((resolve,reject)=>py.FS.syncfs(true,e=>e?reject(e):resolve()));
  py.FS.mkdirTree('/app');
  await Promise.all(['browser_engine.py','browser_bridge.py','curriculum.py','database_practice.py','sp_engine.py','story_engine.py','hidden_stories.json','runner.py','error_feedback.py'].map(async name=>{
    const response=await fetch(new URL('engine/'+name+'?v=20261215-1',import.meta.url),{cache:'no-store'});
    if(!response.ok)throw Error('课程文件加载失败：'+name);
    py.FS.writeFile('/app/'+name,await response.text());
  }));
  py.runPython("import sys; sys.path.insert(0, '/app'); from browser_bridge import dispatch");
}
onmessage=event=>{
  const {id,path,body}=event.data;
  chain=chain.then(async()=>{
    activeId=id;
    try{
      postMessage({id,phase:'loading',message:ready?'正在准备检查……':'正在加载运行环境，首次下载或恢复运行需要稍候……'});
      ready ||= initialize().catch(error=>{ready=null;throw error});await ready;
      if(path==='grade' && /\b(numpy|pandas)\b/.test(body?.code||'')){
        postMessage({id,phase:'loading',message:'正在下载并加载 NumPy / pandas 学习库，下载时间不计入代码运行限制……'});await py.loadPackage(['numpy','pandas']);
      }
      if(path==='grade')postMessage({id,phase:'running',message:'正在运行并检查答案……'});
      py.globals.set('_path',path);py.globals.set('_payload',JSON.stringify(body??null));
      const value=JSON.parse(py.runPython('dispatch(_path, _payload)'));
      postMessage({id,phase:'saving',message:'正在保存学习进度……'});
      // Persistence must complete before confirming any mutation to the page.
      await new Promise((resolve,reject)=>py.FS.syncfs(false,e=>e?reject(e):resolve()));
      postMessage({id,value});
    }catch(error){postMessage({id,error:'未能完成：'+error.message});}
  });
};
