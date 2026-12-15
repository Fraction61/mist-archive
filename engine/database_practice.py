"""Run learner DDL/DML only in disposable, constrained SQLite databases."""
import sqlite3
import re

def lesson_schema(lesson):
 db=fixture(lesson['id'],False)
 try:
  tables=[r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")]
  return {t:{'columns':[r[1] for r in db.execute(f'PRAGMA table_info({t})')],'rows':db.execute(f'SELECT * FROM {t}').fetchall()} for t in tables}
 finally:db.close()

def fixture(id,variant):
 db=sqlite3.connect(':memory:');db.execute('PRAGMA foreign_keys=ON')
 if id in {'s28','s29'}:
  db.executescript("CREATE TABLE instruments(id INTEGER PRIMARY KEY,symbol VARCHAR(20) NOT NULL); INSERT INTO instruments VALUES(1,'000001'),(2,'000002');")
  if variant:db.execute("INSERT INTO instruments VALUES(9,'009999')")
 if id in {'s30','s31'}:
  db.executescript("CREATE TABLE daily_prices(symbol VARCHAR(20) NOT NULL,trade_date DATE NOT NULL,close_price DECIMAL(18,4) NOT NULL,PRIMARY KEY(symbol,trade_date)); INSERT INTO daily_prices VALUES('000001','2025-01-02',9.5),('000001','2025-01-03',11),('000002','2025-01-02',20);")
  if variant:db.execute("INSERT INTO daily_prices VALUES('009999','2025-01-02',30)")
 return db

def snapshot(db):
 result={}
 for (table,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"):
  if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',table):raise ValueError('请使用任务给出的表名。')
  columns=[(r[1],r[2].upper().replace(' ',''),r[3],r[4],r[5]) for r in db.execute(f'PRAGMA table_info({table})')]
  foreign=sorted(tuple(r[2:]) for r in db.execute(f'PRAGMA foreign_key_list({table})'))
  indexes=sorted((r[2],tuple(x[2] for x in db.execute(f'PRAGMA index_info("{r[1]}")'))) for r in db.execute(f'PRAGMA index_list({table})') if r[2]!='pk')
  result[table]=(columns,foreign,indexes,sorted(db.execute(f'SELECT * FROM {table}').fetchall(),key=repr))
 return result

def execute(db,code):
 denied={sqlite3.SQLITE_ATTACH,sqlite3.SQLITE_DETACH,sqlite3.SQLITE_PRAGMA,sqlite3.SQLITE_CREATE_TRIGGER,sqlite3.SQLITE_CREATE_VIEW,sqlite3.SQLITE_DROP_VIEW}
 def authorize(action,a,b,*rest):
  if action in denied or action==sqlite3.SQLITE_FUNCTION and str(b).lower() in {'load_extension','writefile','readfile'}:return sqlite3.SQLITE_DENY
  return sqlite3.SQLITE_OK
 ticks=0
 def limit():
  nonlocal ticks
  ticks+=1;return ticks>1000
 db.set_progress_handler(limit,1000);db.set_authorizer(authorize)
 try:db.executescript(code)
 finally:db.set_authorizer(None);db.set_progress_handler(None,0)

def evaluate(lesson,code):
 if len(code)>12000:return {'ok':False,'message':'代码过长，请只完成本关任务。'}
 tests=[];preview=[];columns=[]
 for variant in (False,True):
  actual=fixture(lesson['id'],variant);expected=fixture(lesson['id'],variant)
  try:
   execute(actual,code);execute(expected,lesson['answer'])
   observed=snapshot(actual);target=snapshot(expected);tests.append(observed==target)
   if not variant:
    columns=['表名','列名','类型','非空','主键顺序']
    preview=[[table,*[col[i] for i in (0,1,2,4)]] for table,value in observed.items() for col in value[0]]
    if lesson['id'] in {'s29','s30','s31'}:
     table='instruments' if lesson['id']=='s29' else 'daily_prices'
     columns=[r[1] for r in actual.execute(f'PRAGMA table_info({table})')];preview=actual.execute(f'SELECT * FROM {table}').fetchall()
  except (sqlite3.Error,ValueError) as exc:return {'ok':False,'message':'SQL 提示：'+str(exc),'tests':tests}
  finally:actual.close();expected.close()
 return {'ok':all(tests),'tests':tests,'rows':preview,'columns':columns,'message':'表结构、约束与两组数据检查通过。' if all(tests) else '还未满足任务：核对列类型、非空、主键、外键，以及是否误改了其他记录。'}
