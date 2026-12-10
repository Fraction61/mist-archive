import {loadPyodide} from './runtime/pyodide.mjs';
let py, ready, chain=Promise.resolve();
async function initialize() {
  py=await loadPyodide({indexURL:new URL('./runtime/',import.meta.url).href});
  await py.loadPackage(['sqlite3']);
  py.FS.mkdirTree('/data');py.FS.mount(py.FS.filesystems.IDBFS,{},'/data');
  await new Promise((resolve,reject)=>py.FS.syncfs(true,e=>e?reject(e):resolve()));
  py.FS.mkdirTree('/app');
  for(const name of ['browser_engine.py','browser_bridge.py','curriculum.py','sp_engine.py','story_engine.py','hidden_stories.json','runner.py','error_feedback.py']){
    const response=await fetch(new URL('engine/'+name,import.meta.url));
    if(!response.ok)throw Error('课程文件加载失败：'+name);
    py.FS.writeFile('/app/'+name,await response.text());
  }
  py.runPython("import sys; sys.path.insert(0, '/app'); from browser_bridge import dispatch");
}
onmessage=event=>{
  const {id,path,body}=event.data;
  chain=chain.then(async()=>{
    try{
      ready ||= initialize();await ready;
      if(path==='grade' && /\b(numpy|pandas)\b/.test(body?.code||'')){
        postMessage({id,loading:true});await py.loadPackage(['numpy','pandas']);
      }
      if(path==='grade')postMessage({id,running:true});
      py.globals.set('_path',path);py.globals.set('_payload',JSON.stringify(body??null));
      const value=JSON.parse(py.runPython('dispatch(_path, _payload)'));
      // Persistence must complete before confirming any mutation to the page.
      await new Promise((resolve,reject)=>py.FS.syncfs(false,e=>e?reject(e):resolve()));
      postMessage({id,value});
    }catch(error){postMessage({id,error:'未能完成：'+error.message});}
  });
};
