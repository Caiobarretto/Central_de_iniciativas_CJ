"""Rotas adicionais de POPs; reutiliza identidade, banco e administração da Central."""
import json,base64,hmac,hashlib,time,logging,re,gzip
from urllib.parse import parse_qs
from http.cookies import SimpleCookie
import pops_store as store

PAGE='/pops'
def accepts_gzip(header):
 for item in header.lower().split(','):
  parts=[p.strip() for p in item.split(';')]
  if parts[0]!='gzip':continue
  try:q=next((float(p.split('=',1)[1]) for p in parts[1:] if p.startswith('q=')),1)
  except (ValueError,IndexError):q=0
  if q>0:return True
 return False
def cookie(env):
 jar=SimpleCookie()
 try:jar.load(env.get('HTTP_COOKIE',''));return jar['cj_pops_csrf'].value if 'cj_pops_csrf' in jar else ''
 except Exception:return ''
def reply(start,code,obj=None,raw=None,mime='application/json; charset=utf-8',extra=None):
 body=raw if raw is not None else store.dumps(obj or {}).encode();codes={200:'OK',302:'Found',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',409:'Conflict',413:'Payload Too Large',500:'Internal Server Error'}
 headers=[('Content-Type',mime),('Content-Length',str(len(body))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','same-origin')]
 if mime.startswith('text/html'):headers.extend([('X-Frame-Options','SAMEORIGIN'),('Content-Security-Policy',"default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' blob:; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'")])
 start(f'{code} {codes[code]}',headers+(extra or []));return [body]
def payload(env):
 try:n=int(env.get('CONTENT_LENGTH') or 0)
 except ValueError:raise store.Problem('Tamanho de envio inválido.')
 if not 0<n<=18*1024*1024:raise store.Problem('Envio muito grande. Use arquivos de até 12 MB.',413)
 if 'application/json' not in env.get('CONTENT_TYPE',''):raise store.Problem('Formato de envio inválido.')
 try:p=json.loads(env['wsgi.input'].read(n))
 except (ValueError,UnicodeError):raise store.Problem('Dados de envio inválidos.')
 if not isinstance(p,dict):raise store.Problem('Dados inválidos.')
 return p

def raw_upload(p):
 name=store.text(p.get('name',''),180).replace('\\','/').split('/')[-1]
 if not name:raise store.Problem('Informe o nome do arquivo.')
 try:raw=base64.b64decode(p.get('content',''),validate=True)
 except (ValueError,TypeError):raise store.Problem('O arquivo não pôde ser lido.')
 if not raw or len(raw)>store.MAX_FILE:raise store.Problem('Use arquivos de até 12 MB.',413)
 return raw,name

def guard_write(env,server,user):
 token=cookie(env);header=env.get('HTTP_X_CSRF_TOKEN','');origin=env.get('HTTP_ORIGIN','');expected=server.PUBLIC_URL.rstrip('/')
 if origin!=expected or not token or not hmac.compare_digest(token,header):raise store.Problem('A sessão de edição expirou. Atualize o módulo antes de tentar novamente.',403)
 with server.connect() as c:
  row=c.execute('SELECT email,expires FROM cj_pops_csrf WHERE token_hash=?',(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
  if not row or row[0]!=user['email'].lower() or row[1]<=time.time():raise store.Problem('A sessão de edição expirou. Atualize o módulo.',403)

def handle(env,start,server):
 path=env.get('PATH_INFO','');method=env.get('REQUEST_METHOD','GET');q=parse_qs(env.get('QUERY_STRING',''))
 try:
  user=server.sso_auth.current(env,server.connect)
  if not user:return reply(start,302,extra=[('Location','/')]) if path in ('/pops','/pops/') else reply(start,401,{'error':'Entre na Central para consultar os procedimentos.'})
  # Full module administration also requires the existing password session.
  permission=store.role(user,server.connect);admin=permission and bool(server.session(env))
  if path in ('/pops','/pops/'):
   if method!='GET':return reply(start,405)
   html=(store.ROOT/'index.html').read_text(encoding='utf-8').replace('/*__STYLE__*/',(store.ROOT/'style.css').read_text(encoding='utf-8')).replace('/*__SCRIPT__*/',(store.ROOT/'app.js').read_text(encoding='utf-8'))
   raw=html.encode();compressed=accepts_gzip(env.get('HTTP_ACCEPT_ENCODING',''))
   return reply(start,200,raw=gzip.compress(raw,compresslevel=3) if compressed else raw,mime='text/html; charset=utf-8',extra=[('Vary','Accept-Encoding')]+([('Content-Encoding','gzip')] if compressed else []))
  if path=='/api/pops/catalog':
   if method!='GET':return reply(start,405)
   result=store.catalog(server.connect,user,admin,q.get('q',[''])[0][:200],q.get('nucleus',[''])[0][:80],q.get('mode',['published'])[0]);token,new=store.csrf(server.connect,user,cookie(env));result['csrf']=token;result['hasAdminPermission']=permission
   extra=[('Set-Cookie','cj_pops_csrf='+token+'; Path=/; HttpOnly; SameSite=Strict; Max-Age=28800'+('; Secure' if server.PUBLIC_URL.startswith('https://') else ''))] if new else []
   return reply(start,200,result,extra=extra)
  if path=='/api/pops/document':
   if method!='GET':return reply(start,405)
   return reply(start,200,store.detail(server.connect,user,admin,q.get('id',[''])[0],q.get('version',[''])[0]))
  if path=='/api/pops/accesses':
   if method!='GET':return reply(start,405)
   return reply(start,200,store.access_report(server.connect,user,admin,q.get('id',[''])[0]))
  if path=='/api/pops/report':
   if method!='GET':return reply(start,405)
   return reply(start,200,store.report(server.connect,user,admin,q.get('id',[''])[0],q.get('version',[''])[0]))
  if path=='/api/pops/file':
   if method!='GET':return reply(start,405)
   fid=q.get('id',[''])[0]
   with server.connect() as c:
    row=c.execute('SELECT pop_id,name,mime,content FROM cj_pops_files WHERE id=?',(fid,)).fetchone()
    if not row:raise store.Problem('Anexo não encontrado.',404)
    doc=store.getdoc(c,row[0]);ns=store.nuclei(c);allowed=False
    for status,nucleus,content in c.execute('SELECT status,nucleus,data FROM cj_pops_versions WHERE pop_id=?',(row[0],)).fetchall():
     v={'status':status,'nucleus':nucleus,'content':json.loads(content)}
     if store.can_see(doc,v,user,admin,ns) and fid in store.file_refs(v['content']):allowed=True;break
    store.require(allowed,'Este anexo pertence a uma versão que não está disponível.',403)
   name=re.sub(r'[^A-Za-z0-9_.-]','_',row[1]);disposition='inline' if row[2].startswith('image/') else 'attachment'
   return reply(start,200,raw=base64.b64decode(row[3]),mime=row[2],extra=[('Content-Disposition',disposition+'; filename="'+name+'"')])
  if path=='/api/pops/admin':
   if method!='GET':return reply(start,405)
   return reply(start,200,store.management(server.connect,user,admin))
  routes={'/api/pops/create','/api/pops/import','/api/pops/action','/api/pops/upload','/api/pops/progress','/api/pops/read','/api/pops/nucleus','/api/pops/visit'}
  if path in routes:
   if method!='POST':return reply(start,405)
   guard_write(env,server,user);p=payload(env)
   if path=='/api/pops/visit':out=store.visit(server.connect,user,admin,p)
   elif path=='/api/pops/create':out=store.create(server.connect,user,admin,p)
   elif path=='/api/pops/import':
    raw,name=raw_upload(p);out=store.create(server.connect,user,admin,p,raw,name)
   elif path=='/api/pops/upload':
    raw,name=raw_upload(p);out=store.upload(server.connect,user,admin,p,raw,name)
   elif path=='/api/pops/action':out=store.mutate(server.connect,user,admin,p)
   elif path=='/api/pops/progress':out=store.reading(server.connect,user,admin,p,True)
   elif path=='/api/pops/read':out=store.reading(server.connect,user,admin,p)
   else:out=store.save_nucleus(server.connect,user,admin,p)
   return reply(start,200,out)
  return reply(start,404,{'error':'Endereço não encontrado.'})
 except store.Problem as e:return reply(start,e.code,{'error':str(e)})
 except (ValueError,TypeError,KeyError,AttributeError) as e:
  logging.warning('Envio inválido no módulo POPs: %s',type(e).__name__);return reply(start,400,{'error':str(e) if isinstance(e,ValueError) else 'Confira os dados enviados.'})
 except Exception:
  logging.exception('Falha no módulo POPs');return reply(start,500,{'error':'Não foi possível concluir a operação. Atualize para conferir o resultado antes de tentar novamente.'})
