from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sqlite3,json,datetime,webbrowser,threading,tempfile,zipfile,io,base64,sys,ipaddress,time
ROOT=Path(__file__).resolve().parent
DB=ROOT/'data'/'nemesis.sqlite3'; DB.parent.mkdir(exist_ok=True)
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY,name TEXT,category TEXT,xp INTEGER,active INTEGER DEFAULT 1); CREATE TABLE IF NOT EXISTS logs(habit INTEGER,day TEXT,xp INTEGER,PRIMARY KEY(habit,day)); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE IF NOT EXISTS missions(id INTEGER PRIMARY KEY,name TEXT,target INTEGER,progress INTEGER DEFAULT 0);''')
 cols={r['name'] for r in c.execute('PRAGMA table_info(logs)')}
 if 'status' not in cols: c.execute("ALTER TABLE logs ADD COLUMN status TEXT NOT NULL DEFAULT 'done'")
 if 'recorded' not in cols: c.execute('ALTER TABLE logs ADD COLUMN recorded TEXT')
 cols={r['name'] for r in c.execute('PRAGMA table_info(habits)')}
 if 'start' not in cols: c.execute("ALTER TABLE habits ADD COLUMN start TEXT NOT NULL DEFAULT '0001-01-01'")
 if 'end' not in cols: c.execute('ALTER TABLE habits ADD COLUMN end TEXT')
 if not c.execute("SELECT 1 FROM settings WHERE key='initialized'").fetchone():
  c.execute("INSERT INTO settings VALUES('initialized','1')")
 else:
  if c.execute('SELECT 1 FROM habits').fetchone(): c.execute("INSERT OR IGNORE INTO settings VALUES('onboarded','1')")
 for col,typ in [('kind',"TEXT DEFAULT 'count'"),('unit',"TEXT DEFAULT 'actividades'"),('archived','INTEGER DEFAULT 0')]:
  if col not in {r['name'] for r in c.execute('PRAGMA table_info(missions)')}: c.execute(f'ALTER TABLE missions ADD COLUMN {col} {typ}')
with db() as c:
 c.execute("CREATE TABLE IF NOT EXISTS schedules(habit INTEGER, effective TEXT, mask INTEGER, PRIMARY KEY(habit,effective))")
 c.execute("CREATE TABLE IF NOT EXISTS undo_log(habit INTEGER, day TEXT, previous TEXT, PRIMARY KEY(habit,day))")
with db() as c:
 c.execute('CREATE TABLE IF NOT EXISTS habit_periods(habit INTEGER,start TEXT,end TEXT,PRIMARY KEY(habit,start))')
 c.execute('INSERT OR IGNORE INTO habit_periods SELECT id,start,end FROM habits')
 if 'expires' not in {r['name'] for r in c.execute('PRAGMA table_info(undo_log)')}: c.execute('ALTER TABLE undo_log ADD COLUMN expires REAL DEFAULT 0')
LAN='--lan' in sys.argv
def allowed_host(host):
 if host in ('127.0.0.1:8765','localhost:8765'): return True
 try: return LAN and host.endswith(':8765') and ipaddress.ip_address(host.rsplit(':',1)[0]).is_private
 except ValueError: return False
def scheduled(c,h,day):
 r=c.execute('SELECT mask FROM schedules WHERE habit=? AND effective<=? ORDER BY effective DESC LIMIT 1',(h,str(day))).fetchone()
 return bool((r[0] if r else 127)&(1<<day.weekday()))
def capacity(c):
 level=1+c.execute("SELECT COALESCE(SUM(xp),0) FROM logs WHERE status='done'").fetchone()[0]//500
 return 5+sum(level>=n for n in (5,10,20,30,50,75,100))
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'public'),**kw)
 def reply(self,obj,status=200):
  b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  if not allowed_host(self.headers.get('Host','')): return self.reply({'error':'Host inválido'},403)
  if self.path=='/api/backup':
   with tempfile.TemporaryDirectory() as td:
    target=Path(td)/'nemesis.sqlite3'
    with db() as src, sqlite3.connect(target) as dst: src.backup(dst)
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z: z.write(target,'data/nemesis.sqlite3')
    b=buf.getvalue(); self.send_response(200); self.send_header('Content-Type','application/zip'); self.send_header('Content-Disposition','attachment; filename="NEMESIS-respaldo.zip"'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b); return
  if self.path!='/api/state': return super().do_GET()
  with db() as c: self.reply({t:[dict(r) for r in c.execute('SELECT * FROM '+t)] for t in ['habits','logs','settings','missions','schedules','habit_periods']})
 def do_POST(self):
  try:
   assert allowed_host(self.headers.get('Host','')), 'Host inválido'
   assert self.headers.get('Origin') in (None,'http://'+self.headers.get('Host','')), 'Origen inválido'
   assert 0<int(self.headers['Content-Length'])<=4000000, 'Solicitud demasiado grande'
   p=json.loads(self.rfile.read(int(self.headers['Content-Length']))); a=p['action']
   with db() as c:
    if a=='onboard':
     assert not c.execute("SELECT 1 FROM settings WHERE key='onboarded'").fetchone(), 'Configuración ya realizada'
     hs=p['habits']; assert 1<=len(hs)<=5
     for h in hs:
      name=h['name'].strip(); cat=h['category'].strip(); xp=int(h['xp']); assert name and cat and xp in (10,25,50,100,250)
      c.execute('INSERT INTO habits(name,category,xp,start) VALUES(?,?,?,?)',(name,cat,xp,str(datetime.date.today())))
     c.execute("INSERT INTO settings VALUES('onboarded','1')")
     name=p.get('profile_name','').strip(); assert len(name)<=60; c.execute("INSERT OR REPLACE INTO settings VALUES('profile_name',?)",(name,))
    elif a=='reset':
     assert p.get('confirm')=='RESTABLECER'
     for table in ('logs','habits','missions','settings','schedules','undo_log','habit_periods'): c.execute('DELETE FROM '+table)
     c.execute("INSERT INTO settings VALUES('initialized','1')")
    elif a=='schedule':
     h=int(p['id']); mask=int(p['mask']); assert 1<=mask<=127 and c.execute('SELECT 1 FROM habits WHERE id=? AND active=1',(h,)).fetchone(), 'Frecuencia inválida'
     c.execute('INSERT OR REPLACE INTO schedules VALUES(?,?,?)',(h,str(datetime.date.today()+datetime.timedelta(days=1)),mask))
    elif a=='undo':
     h=int(p['id']); day=p['day']; r=c.execute('SELECT previous FROM undo_log WHERE habit=? AND day=? AND expires>=?',(h,day,time.time())).fetchone(); assert r, 'No hay acción para deshacer'
     c.execute('DELETE FROM logs WHERE habit=? AND day=?',(h,day)); old=json.loads(r[0])
     if old: c.execute('INSERT INTO logs(habit,day,xp,status,recorded) VALUES(?,?,?,?,?)',(old['habit'],old['day'],old['xp'],old['status'],old['recorded']))
     c.execute('DELETE FROM undo_log WHERE habit=? AND day=?',(h,day))
    elif a=='check':
     day=datetime.date.fromisoformat(p['day']); now=datetime.date.today(); assert day<=now
     h=c.execute('SELECT * FROM habits WHERE id=?',(int(p['id']),)).fetchone(); assert h and c.execute('SELECT 1 FROM habit_periods WHERE habit=? AND start<=? AND (end IS NULL OR end>?)',(h['id'],str(day),str(day))).fetchone()
     assert scheduled(c,h['id'],day), 'Día de descanso'; status=p['status']; assert status in ('done','missed','unknown')
     if status=='unknown': raise ValueError('Selecciona realizado o no realizado')
     else:
      old=c.execute('SELECT * FROM logs WHERE habit=? AND day=?',(p['id'],str(day))).fetchone()
      if not old or old['status']!=status:
       c.execute('INSERT OR REPLACE INTO undo_log(habit,day,previous,expires) VALUES(?,?,?,?)',(h['id'],str(day),json.dumps(dict(old) if old else None),time.time()+15))
       c.execute('INSERT OR REPLACE INTO logs(habit,day,xp,status,recorded) VALUES(?,?,?,?,?)',(p['id'],str(day),h['xp'] if status=='done' else 0,status,str(now)))
    elif a=='habit':
     name=p['name'].strip(); cat=p['category'].strip(); xp=int(p['xp']); assert name and cat and xp in [10,25,50,100,250]
     if p.get('id'): c.execute('UPDATE habits SET name=? WHERE id=?',(name,p['id']))
     else:
      assert c.execute('SELECT COUNT(*) FROM habits WHERE active=1').fetchone()[0]<capacity(c), 'Capacidad de hábitos alcanzada'
      c.execute('INSERT INTO habits(name,category,xp,start) VALUES(?,?,?,?)',(name,cat,xp,str(datetime.date.today())))
    elif a=='archive':
     end=str(datetime.date.today()+datetime.timedelta(days=1)); assert c.execute('SELECT 1 FROM habits WHERE id=? AND active=1',(p['id'],)).fetchone()
     c.execute('UPDATE habits SET active=0,end=? WHERE id=?',(end,p['id'])); c.execute('UPDATE habit_periods SET end=? WHERE habit=? AND end IS NULL',(end,p['id']))
    elif a=='restore':
     assert c.execute('SELECT COUNT(*) FROM habits WHERE active=1').fetchone()[0]<capacity(c), 'Capacidad de hábitos alcanzada'
     h=c.execute('SELECT * FROM habits WHERE id=? AND active=0',(p['id'],)).fetchone(); assert h
     start=max(str(datetime.date.today()+datetime.timedelta(days=1)),h['end'] or '')
     c.execute('INSERT INTO habit_periods VALUES(?,?,NULL)',(h['id'],start)); c.execute('UPDATE habits SET active=1,end=NULL WHERE id=?',(h['id'],))
    elif a=='setting':
     assert p['key'].startswith(('tour4_','tour5_')) or p['key'] in ['theme','profile_name','celebrations','sounds','evo_stage_0','evo_stage_1','evo_stage_2','evo_1','evo_5','evo_10','evo_20','evo_30','evo_50','evo_75','evo_100','portrait','emblem','low','mid','high','accent','traffic','tour','badge']; assert len(p['value'])<3000000; assert p['key']!='profile_name' or len(p['value'])<=60; c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(p['key'],p['value']))
    elif a=='achievements':
     for key in p['ids']:
      assert isinstance(key,str) and len(key)<50 and key.replace('_','').isalnum()
      c.execute('INSERT OR IGNORE INTO settings VALUES(?,?)',('achievement_'+key,'1'))
    elif a=='mission':
     kind=p.get('kind','count'); assert kind in ('simple','count','steps'); target=1 if kind=='simple' else int(p['target']); assert p['name'].strip() and target>0
     if p.get('id'): c.execute('UPDATE missions SET name=?,target=?,kind=?,unit=?,progress=MIN(progress,?) WHERE id=?',(p['name'],target,kind,p.get('unit',''),target,p['id']))
     else: c.execute('INSERT INTO missions(name,target,kind,unit) VALUES(?,?,?,?)',(p['name'],target,kind,p.get('unit','')))
    elif a=='mission_archive': c.execute('UPDATE missions SET archived=1 WHERE id=?',(p['id'],))
    elif a=='mission_delete': c.execute('DELETE FROM missions WHERE id=?',(p['id'],))
    elif a=='delete_habit':
     assert not c.execute('SELECT 1 FROM logs WHERE habit=?',(p['id'],)).fetchone(), 'El hábito tiene historial'; assert not c.execute('SELECT 1 FROM habit_periods WHERE habit=? AND start<?',(p['id'],str(datetime.date.today()))).fetchone(), 'El hábito tiene días históricos; archívalo'; c.execute('DELETE FROM habits WHERE id=?',(p['id'],)); c.execute('DELETE FROM habit_periods WHERE habit=?',(p['id'],)); c.execute('DELETE FROM schedules WHERE habit=?',(p['id'],))
    elif a=='substitute':
     h=c.execute('SELECT * FROM habits WHERE id=? AND active=1',(p['id'],)).fetchone(); assert h and p['name'].strip(); now=str(datetime.date.today()); start=str(datetime.date.today()+datetime.timedelta(days=1))
     c.execute('UPDATE habits SET active=0,end=? WHERE id=?',(start,h['id'])); c.execute('UPDATE habit_periods SET end=? WHERE habit=? AND end IS NULL',(start,h['id'])); c.execute('INSERT INTO habits(name,category,xp,start) VALUES(?,?,?,?)',(p['name'],h['category'],h['xp'],start))
    elif a=='demo_start':
     assert p.get('confirm') is True
     day=datetime.date.fromisoformat(p['day']); assert datetime.date(1900,1,1)<=day<=datetime.date.today(), 'Fecha inválida'
     old=c.execute("SELECT value FROM settings WHERE key='demo_date'").fetchone()
     c.execute("INSERT OR REPLACE INTO settings VALUES('demo_date',?)",(str(day),))
     # Only extend initial cohort; never extend later substitutions or erase logs.
     first=c.execute("SELECT MIN(start) FROM habits WHERE start>'1900-01-01'").fetchone()[0]
     if first and str(day)<first: c.execute('UPDATE habits SET start=? WHERE start=?',(str(day),first)); c.execute('UPDATE habit_periods SET start=? WHERE start=?',(str(day),first))
    elif a=='progress': c.execute('UPDATE missions SET progress=MAX(0,MIN(target,?)) WHERE id=?',(int(p['progress']),p['id']))
    else: raise ValueError('Acción desconocida')
    c.execute('INSERT OR IGNORE INTO habit_periods SELECT id,start,end FROM habits')
   self.reply({'ok':True})
  except Exception as e: self.reply({'error':str(e) or 'Datos inválidos'},400)
if __name__=='__main__':
 url='http://127.0.0.1:8765'; print('NÉMESIS: '+url); threading.Timer(1,lambda:webbrowser.open(url)).start(); ThreadingHTTPServer(('0.0.0.0' if LAN else '127.0.0.1',8765),Handler).serve_forever()
