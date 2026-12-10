from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
import sqlite3,json,datetime,webbrowser,threading
ROOT=Path(__file__).resolve().parent
DB=ROOT/'data'/'nemesis.sqlite3'; DB.parent.mkdir(exist_ok=True)
def db():
 c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
with db() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS habits(id INTEGER PRIMARY KEY,name TEXT,category TEXT,xp INTEGER,active INTEGER DEFAULT 1); CREATE TABLE IF NOT EXISTS logs(habit INTEGER,day TEXT,xp INTEGER,PRIMARY KEY(habit,day)); CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT); CREATE TABLE IF NOT EXISTS missions(id INTEGER PRIMARY KEY,name TEXT,target INTEGER,progress INTEGER DEFAULT 0);''')
 if not c.execute("SELECT 1 FROM settings WHERE key='initialized'").fetchone():
  c.executemany('INSERT INTO habits(name,category,xp) VALUES(?,?,?)',[(n,k,x) for n,k,x in [('Buscar empleo','Empleabilidad',50),('Estudiar inglés','Formación',25),('Programación','Formación',50),('Actividad física','Salud',50),('Leer','Formación',10),('Organizar habitación','Organización',10),('Avanzar en proyectos','Proyectos',50),('Tomar agua','Bienestar',10),('Descansar','Bienestar',10),('Planificar el día','Organización',10)]]); c.execute("INSERT INTO settings VALUES('initialized','1')")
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
    if a=='check':
     day=datetime.date.fromisoformat(p['day']); assert day<=datetime.date.today(); h=c.execute('SELECT xp FROM habits WHERE id=? AND active=1',(int(p['id']),)).fetchone(); assert h
     if p['checked']: c.execute('INSERT OR IGNORE INTO logs VALUES(?,?,?)',(p['id'],str(day),h['xp']))
     else: c.execute('DELETE FROM logs WHERE habit=? AND day=?',(p['id'],str(day)))
    elif a=='habit':
     name=p['name'].strip(); cat=p['category'].strip(); xp=int(p['xp']); assert name and cat and xp in [10,25,50,100,250]
     if p.get('id'): c.execute('UPDATE habits SET name=?,category=?,xp=? WHERE id=?',(name,cat,xp,p['id']))
     else: c.execute('INSERT INTO habits(name,category,xp) VALUES(?,?,?)',(name,cat,xp))
    elif a=='archive': c.execute('UPDATE habits SET active=0 WHERE id=?',(p['id'],))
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
