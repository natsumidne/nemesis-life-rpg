from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sqlite3,json,datetime,webbrowser,threading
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
def capacity(c):
 level=1+c.execute("SELECT COALESCE(SUM(xp),0) FROM logs WHERE status='done'").fetchone()[0]//500
 return 5+sum(level>=n for n in (5,10,20,30,50,75,100))
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'public'),**kw)
 def reply(self,obj,status=200):
  b=json.dumps(obj,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
 def do_GET(self):
  if self.path!='/api/state': return super().do_GET()
  with db() as c: self.reply({t:[dict(r) for r in c.execute('SELECT * FROM '+t)] for t in ['habits','logs','settings','missions']})
 def do_POST(self):
  try:
   p=json.loads(self.rfile.read(int(self.headers['Content-Length']))); a=p['action']
   with db() as c:
    if a=='onboard':
     assert not c.execute("SELECT 1 FROM settings WHERE key='onboarded'").fetchone(), 'Configuración ya realizada'
     hs=p['habits']; assert 1<=len(hs)<=5
     for h in hs:
      name=h['name'].strip(); cat=h['category'].strip(); xp=int(h['xp']); assert name and cat and xp in (10,25,50,100,250)
      c.execute('INSERT INTO habits(name,category,xp,start) VALUES(?,?,?,?)',(name,cat,xp,str(datetime.date.today())))
     c.execute("INSERT INTO settings VALUES('onboarded','1')")
    elif a=='check':
     day=datetime.date.fromisoformat(p['day']); now=datetime.date.today(); assert day<=now
     h=c.execute('SELECT * FROM habits WHERE id=?',(int(p['id']),)).fetchone(); assert h and h['start']<=str(day) and (not h['end'] or str(day)<h['end'])
     status=p['status']; assert status in ('done','missed','unknown')
     if status=='unknown': c.execute('DELETE FROM logs WHERE habit=? AND day=?',(p['id'],str(day)))
     else:
      old=c.execute('SELECT * FROM logs WHERE habit=? AND day=?',(p['id'],str(day))).fetchone()
      if not old or old['status']!=status: c.execute('INSERT OR REPLACE INTO logs(habit,day,xp,status,recorded) VALUES(?,?,?,?,?)',(p['id'],str(day),h['xp'] if status=='done' else 0,status,str(now)))
    elif a=='habit':
     name=p['name'].strip(); cat=p['category'].strip(); xp=int(p['xp']); assert name and cat and xp in [10,25,50,100,250]
     if p.get('id'): c.execute('UPDATE habits SET name=?,category=?,xp=? WHERE id=?',(name,cat,xp,p['id']))
     else:
      assert c.execute('SELECT COUNT(*) FROM habits WHERE active=1').fetchone()[0]<capacity(c), 'Capacidad de hábitos alcanzada'
      c.execute('INSERT INTO habits(name,category,xp,start) VALUES(?,?,?,?)',(name,cat,xp,str(datetime.date.today())))
    elif a=='archive': c.execute('UPDATE habits SET active=0,end=? WHERE id=?',(str(datetime.date.today()+datetime.timedelta(days=1)),p['id']))
    elif a=='setting':
     assert p['key'] in ['portrait','emblem','low','mid','high','accent']; assert len(p['value'])<3000000; c.execute('INSERT OR REPLACE INTO settings VALUES(?,?)',(p['key'],p['value']))
    elif a=='mission':
     assert p['name'].strip() and int(p['target'])>0; c.execute('INSERT INTO missions(name,target) VALUES(?,?)',(p['name'],int(p['target'])))
    elif a=='progress': c.execute('UPDATE missions SET progress=MAX(0,MIN(target,?)) WHERE id=?',(int(p['progress']),p['id']))
    else: raise ValueError('Acción desconocida')
   self.reply({'ok':True})
  except Exception as e: self.reply({'error':str(e) or 'Datos inválidos'},400)
if __name__=='__main__':
 url='http://127.0.0.1:8765'; print('NÉMESIS: '+url); threading.Timer(1,lambda:webbrowser.open(url)).start(); ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
