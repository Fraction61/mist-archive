"""Short-lived local teaching evaluator. Not a general-purpose security sandbox."""
import ast, builtins, contextlib, io, json, math, sys
ALLOWED={'math','statistics','random','datetime','decimal','itertools','functools','collections','json','csv','io','numpy','pandas'}
BLOCKED={'open','exec','eval','compile','input','globals','locals','vars','getattr','setattr','delattr','breakpoint','help','exit','quit','__import__','memoryview'}
def close(a,b):
    if a is None or b is None: return a is b
    if isinstance(b,bool): return isinstance(a,bool) and a==b
    if isinstance(b,(int,float)):
        return isinstance(a,(int,float)) and not isinstance(a,bool) and math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8)
    if isinstance(b,list): return isinstance(a,(list,tuple)) and len(a)==len(b) and all(close(x,y) for x,y in zip(a,b))
    if isinstance(b,dict): return isinstance(a,dict) and a.keys()==b.keys() and all(close(a[k],v) for k,v in b.items())
    return type(a)==type(b) and a==b
def convert(x):
    if hasattr(x,'tolist'): return convert(x.tolist())
    if isinstance(x,dict): return {str(k):convert(v) for k,v in x.items()}
    if isinstance(x,(tuple,list)): return [convert(v) for v in x]
    if isinstance(x,float) and not math.isfinite(x): return str(x)
    return x
class BoundedIO(io.StringIO):
    def write(self,s):
        if self.tell()+len(s)>8000: raise ValueError('输出太长，请避免在循环里大量打印。')
        return super().write(s)
def main():
    payload=json.load(sys.stdin); code=payload['code']; tree=ast.parse(code)
    for n in ast.walk(tree):
        if isinstance(n,(ast.Import,ast.ImportFrom)):
            names=[a.name.split('.')[0] for a in n.names] if isinstance(n,ast.Import) else [(n.module or '').split('.')[0]]
            if any(x not in ALLOWED for x in names): raise ValueError('本地教学运行器仅开放 math、statistics、pandas、numpy 等数据学习模块。')
        if isinstance(n,ast.Name) and (n.id in BLOCKED or n.id.startswith('__')): raise ValueError('本练习不开放文件、系统或动态代码操作。')
        if isinstance(n,ast.Attribute) and (n.attr.startswith('_') or n.attr.startswith(('read_','to_')) and n.attr not in {'to_list','to_numpy','to_dict'} or n.attr in {'save','load','dump','dumps','system','popen','fromfile','tofile','loadtxt','savetxt','memmap','set_option','seterrcall'}):
            raise ValueError('本练习不开放文件、网络或内部对象操作，请只使用给定数据。')
    original_import=builtins.__import__
    def guarded(name,*args,**kwargs):
        if name.split('.')[0] not in ALLOWED: raise ValueError('暂未开放这个模块。')
        return original_import(name,*args,**kwargs)
    safe={k:v for k,v in vars(builtins).items() if k not in BLOCKED}; safe['__import__']=guarded
    results=[]; compiled=compile(tree,'<你的代码>','exec')
    for i,c in enumerate(payload['cases']):
        env={'__builtins__':safe,**c['env']}; output=BoundedIO()
        try:
            with contextlib.redirect_stdout(output),contextlib.redirect_stderr(output): exec(compiled,env)
            if 'result' not in env: raise ValueError('还没有 result 变量，请将最终答案保存到 result。')
            actual=convert(env['result']); ok=close(actual,c['expected'])
            results.append({'ok':ok,'actual':actual if i==0 else None,'output':output.getvalue() if i==0 else '', 'error':None})
        except Exception as e:
            results.append({'ok':False,'error':type(e).__name__+': '+str(e)[:500]})
    print(json.dumps({'tests':results},ensure_ascii=False,allow_nan=False))
if __name__=='__main__':
    try: main()
    except Exception as e: print(json.dumps({'error':type(e).__name__+': '+str(e)[:500]},ensure_ascii=False))
