"""Escala semanal da sala; leitura autenticada e vínculo conservador com o diretório."""
import json,re,hmac,time,unicodedata,logging
from datetime import datetime,date
from functools import lru_cache
from pathlib import Path
from urllib.parse import parse_qs
from zoneinfo import ZoneInfo
import users_directory,module_permissions
ROOT=Path(__file__).parent/'lugares'
TZ=ZoneInfo('America/Sao_Paulo')
RESERVED={'SJ','EST AUD','EST. AUD','CORRESP'}
NICKNAMES={'RAY':'RAYANNE','DANI':'DANIELLE','WELL':'WELLINGTON','ARI':'ARIELLY','THAI':'THAIANE','DAHPINNY':'DAPHINNY','THALITA':'THALYTA'}
STOP={'DA','DAS','DE','DO','DOS','E'}

def norm(value):return ' '.join(''.join(c for c in unicodedata.normalize('NFD',str(value or '').split('|')[0].upper()) if not unicodedata.combining(c)).split())
def short(value):
 words=str(value or '').split('|')[0].split();return ' '.join([words[0],words[-1]] if len(words)>1 else words).title()
def today():return datetime.now(TZ).date()
def key(label):return NICKNAMES.get(norm(label),norm(label))
def parts(label):
 label=norm(label)
 if label in {'CLARA /LAYLA','CLARA / LAYLA'}:return ['CLARA','LAYLA']
 if label=='CLARA LAILA':return ['CLARA','LAILA']
 return [key(label)]
@lru_cache(maxsize=1)
def model():return json.loads((ROOT/'escala.json').read_text(encoding='utf-8'))
def labels():return sorted({key(s['sourceLabel']) for d in model()['days'] for s in d['seats'] if s['sourceLabel'] and norm(s['sourceLabel']) not in RESERVED})
def setup(connect):
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS cj_seating_meta (id INTEGER PRIMARY KEY,revision INTEGER NOT NULL)')
  c.execute('INSERT INTO cj_seating_meta VALUES (1,1) ON CONFLICT (id) DO NOTHING')
  c.execute('CREATE TABLE IF NOT EXISTS cj_seating_links (label TEXT PRIMARY KEY,emails TEXT NOT NULL)')
  c.execute('CREATE TABLE IF NOT EXISTS cj_seating_audit (id TEXT PRIMARY KEY,actor TEXT NOT NULL,label TEXT NOT NULL,before_data TEXT NOT NULL,after_data TEXT NOT NULL,updated DOUBLE PRECISION NOT NULL)')
def admin_grant(identity,connect):return bool(module_permissions.has(identity,connect,'usuarios') or module_permissions.has(identity,connect,'central'))
def candidates(part,users):
 words=part.split()
 if not words:return []
 first=words[0];exact=[u for u in users if norm(u['name']).split()[0]==first]
 pool=exact if exact else [u for u in users if norm(u['name']).split()[0].startswith(first)]
 if part=='ARIELLY' and not pool:pool=[u for u in users if 'ARIELLY' in norm(u['name']).split()]
 if len(words)>1:
  def matches(u):
   stream=iter([w for w in norm(u['name']).split()[1:] if w not in STOP])
   return all(any(w==token or (len(token)==1 and w.startswith(token)) for w in stream) for token in words[1:])
  pool=[u for u in pool if matches(u)]
 return pool

def resolve(label,users,links):
 label_key=key(label)
 if not label or norm(label) in RESERVED:return [],'reserved',[]
 by_email={u['email'].lower():u for u in users}
 if label_key in links:
  people=[by_email[e] for e in links[label_key] if e in by_email]
  return people,'confirmed',[]
 found={};suggestions={};ambiguous=False
 for part in parts(label):
  hits=candidates(part,users)
  if len(hits)==1:found[hits[0]['email']]=hits[0]
  else:ambiguous=True
  for u in hits:suggestions[u['email']]=u
 return list(found.values()),'partial' if ambiguous and found else 'unconfirmed' if ambiguous else 'automatic',list(suggestions.values())

def read(connect):
 with connect() as c:
  users=[u for u in users_directory.list_users(c) if u.get('active',True)]
  links={label:json.loads(raw) for label,raw in c.execute('SELECT label,emails FROM cj_seating_links').fetchall()}
  revision=c.execute('SELECT revision FROM cj_seating_meta WHERE id=1').fetchone()[0]
 return users,links,revision

def state(connect,identity):
 users,links,revision=read(connect);now=today();days=[];my_email=identity['email'].lower()
 for day in model()['days']:
  seats=[]
  for seat in day['seats']:
   people,status,_=resolve(seat['sourceLabel'],users,links)
   seats.append({**seat,'key':key(seat['sourceLabel']),'resolution':status,'occupants':[{'name':short(u['name']),'isMe':u['email'].lower()==my_email} for u in people],'isMe':any(u['email'].lower()==my_email for u in people)})
  days.append({**day,'seats':seats})
 return {'title':model()['title'],'canvas':model()['canvas'],'days':days,'revision':revision,'today':now.isoformat(),'weekday':now.isoweekday(),'timeZone':'America/Sao_Paulo','recurrence':'Escala semanal recorrente conforme o PowerPoint','sourceName':model()['sourceName'],'sourceNotes':model()['sourceNotes'],'user':{'name':short(identity['name']),'email':identity['email']},'canManage':admin_grant(identity,connect)}

def bindings(connect):
 users,links,revision=read(connect);items=[]
 for label in labels():
  people,status,suggestions=resolve(label,users,links)
  items.append({'key':label,'label':label,'emails':[u['email'] for u in people],'status':status,'suggestions':[{'email':u['email'],'name':short(u['name'])} for u in suggestions]})
 return {'revision':revision,'labels':items,'users':[{'email':u['email'],'name':short(u['name'])} for u in users]}

def save(connect,identity,p):
 import secrets
 if not isinstance(p,dict) or p.get('label') not in labels():raise ValueError('Escolha uma indicação válida da escala.')
 emails=p.get('emails')
 if not isinstance(emails,list) or len(emails)>4 or any(not isinstance(e,str) for e in emails) or len(set(emails))!=len(emails):raise ValueError('Escolha até quatro pessoas para o lugar compartilhado.')
 with connect() as c:
  c.execute('LOCK TABLE cj_seating_meta,cj_seating_links IN EXCLUSIVE MODE' if hasattr(c,'connection') else 'BEGIN IMMEDIATE')
  revision=c.execute('SELECT revision FROM cj_seating_meta WHERE id=1').fetchone()[0]
  if type(p.get('revision')) is not int or p['revision']!=revision:return 409,{'error':'Outro admin alterou os vínculos. Reabra a configuração.'}
  active={u['email'] for u in users_directory.list_users(c) if u.get('active',True)}
  if any(e not in active for e in emails):raise ValueError('Selecione somente usuários ativos da Central.')
  old=c.execute('SELECT emails FROM cj_seating_links WHERE label=?',(p['label'],)).fetchone()
  encoded=json.dumps(emails,ensure_ascii=False)
  c.execute('INSERT INTO cj_seating_links VALUES (?,?) ON CONFLICT (label) DO UPDATE SET emails=excluded.emails',(p['label'],encoded))
  c.execute('INSERT INTO cj_seating_audit VALUES (?,?,?,?,?,?)',(secrets.token_urlsafe(20),identity['email'],p['label'],old[0] if old else 'null',encoded,time.time()))
  c.execute('UPDATE cj_seating_meta SET revision=revision+1 WHERE id=1')
 return 200,{'ok':True,'revision':revision+1}

def reply(start,code,obj=None,raw=None,mime='application/json; charset=utf-8',extra=None):
 body=raw if raw is not None else json.dumps(obj or {},ensure_ascii=False).encode()
 status={200:'OK',302:'Found',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',409:'Conflict',500:'Internal Server Error'}[code]
 start(f'{code} {status}',[('Content-Type',mime),('Content-Length',str(len(body))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','same-origin')]+(extra or []));return [body]

def handle(env,start,server):
 path=env.get('PATH_INFO','');method=env.get('REQUEST_METHOD','GET')
 try:
  identity=server.sso_auth.current(env,server.connect)
  if not identity:return reply(start,302,extra=[('Location','/')]) if path in ('/lugares','/lugares/') else reply(start,401,{'error':'Entre na Central para consultar a escala.'})
  if path in ('/lugares','/lugares/'):
   if method!='GET':return reply(start,405)
   page=(ROOT/'index.html').read_text(encoding='utf-8').replace('/*__STYLE__*/',(ROOT/'style.css').read_text(encoding='utf-8')).replace('/*__SCRIPT__*/',(ROOT/'app.js').read_text(encoding='utf-8'))
   return reply(start,200,raw=page.encode(),mime='text/html; charset=utf-8')
  if path=='/api/seating/state':return reply(start,200,state(server.connect,identity)) if method=='GET' else reply(start,405)
  if path=='/api/seating/plan':
   if method!='GET':return reply(start,405)
   day=parse_qs(env.get('QUERY_STRING','')).get('day',[''])[0]
   if day not in {'1','2','3','4','5'}:return reply(start,400,{'error':'Escolha um dia útil válido.'})
   return reply(start,200,raw=(ROOT/f'dia-{day}.png').read_bytes(),mime='image/png')
  if path=='/api/seating/source':
   if method!='GET':return reply(start,405)
   pdf=parse_qs(env.get('QUERY_STRING','')).get('format',[''])[0]=='pdf'
   name='escala-original.pdf' if pdf else 'escala-original.pptx'
   mime='application/pdf' if pdf else 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
   return reply(start,200,raw=(ROOT/name).read_bytes(),mime=mime,extra=[('Content-Disposition',f'attachment; filename="{name}"')])
  if path=='/api/seating/links':
   session=server.session(env)
   if not admin_grant(identity,server.connect) or not session:return reply(start,403,{'error':'Entre em Administrar na Central com permissão de Usuários ou Central para confirmar os vínculos.'})
   if method=='GET':return reply(start,200,bindings(server.connect))
   if method!='POST':return reply(start,405)
   if env.get('HTTP_ORIGIN')!=server.PUBLIC_URL or not hmac.compare_digest(env.get('HTTP_X_CSRF_TOKEN',''),session[1]):return reply(start,403,{'error':'Sessão administrativa inválida. Atualize a página.'})
   size=int(env.get('CONTENT_LENGTH') or 0)
   if not 0<size<=12000 or 'application/json' not in env.get('CONTENT_TYPE',''):raise ValueError('Dados inválidos.')
   code,out=save(server.connect,identity,json.loads(env['wsgi.input'].read(size)));return reply(start,code,out)
  return reply(start,404,{'error':'Endereço não encontrado.'})
 except (ValueError,TypeError,UnicodeError):return reply(start,400,{'error':'Confira os dados e tente novamente.'})
 except Exception:
  logging.exception('Falha na escala de lugares')
  return reply(start,500,{'error':'Não foi possível carregar a escala. Tente novamente.'})
