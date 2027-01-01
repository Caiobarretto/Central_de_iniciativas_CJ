"""Agenda NAC: dados compartilhados, revisão humana e acesso administrativo por padrão."""
import base64,gzip,hashlib,hmac,json,logging,os,re,secrets,time
from datetime import datetime,date
from pathlib import Path
from urllib.parse import parse_qs
from zoneinfo import ZoneInfo
import nac_contacts_import as parser
ROOT=Path(__file__).parent/'agenda_nac';TZ=ZoneInfo('America/Sao_Paulo')
OUTCOMES={'confirmed','responded','no_response','wrong_number','blocked','reopen','contacted','note'}
VERDICTS={'confirmed','responded','no_response','wrong_number','blocked','reopen'}
KINDS={'lawyer_hint','lawyer','pending','unknown','party_hint','other_hint'}
def dumps(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'))
def short(s):
 w=str(s or '').split('|')[0].split();return ' '.join([w[0],w[-1]] if len(w)>1 else w).title()
class Problem(ValueError):
 def __init__(self,message,code=400):super().__init__(message);self.code=code
def require(value,message,code=400):
 if not value:raise Problem(message,code)
def text(p,key,limit=500):
 value=p.get(key,'');require(isinstance(value,str) and len(value)<=limit and not any(ord(c)<32 and c not in '\n\t' for c in value),'Confira o campo '+key+'.');return value.strip()
def lock(c):c.execute('LOCK TABLE nac_contacts_meta IN EXCLUSIVE MODE' if hasattr(c,'connection') else 'BEGIN IMMEDIATE')
def bump(c):c.execute('UPDATE nac_contacts_meta SET revision=revision+1 WHERE id=1')
def setup(connect):
 with connect() as c:
  c.execute('CREATE TABLE IF NOT EXISTS nac_contacts_meta (id INTEGER PRIMARY KEY,revision INTEGER NOT NULL)');c.execute('INSERT INTO nac_contacts_meta VALUES (1,1) ON CONFLICT (id) DO NOTHING')
  c.execute('CREATE TABLE IF NOT EXISTS nac_contacts_people (id TEXT PRIMARY KEY,name TEXT NOT NULL,search TEXT NOT NULL,kind TEXT NOT NULL,oab TEXT NOT NULL,note TEXT NOT NULL,version INTEGER NOT NULL,created DOUBLE PRECISION NOT NULL,updated DOUBLE PRECISION NOT NULL)')
  c.execute("CREATE TABLE IF NOT EXISTS nac_contacts_points (id TEXT PRIMARY KEY,person_id TEXT NOT NULL,canonical TEXT NOT NULL,raw TEXT NOT NULL,number TEXT NOT NULL,quality TEXT NOT NULL,reason TEXT NOT NULL,note TEXT NOT NULL,version INTEGER NOT NULL,outcome TEXT NOT NULL,actor TEXT NOT NULL,assessed DOUBLE PRECISION NOT NULL,day TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,updated DOUBLE PRECISION NOT NULL,UNIQUE(person_id,canonical))")
  c.execute('CREATE TABLE IF NOT EXISTS nac_contacts_sources (id TEXT PRIMARY KEY,point_id TEXT NOT NULL,batch TEXT NOT NULL,ticket TEXT NOT NULL,client TEXT NOT NULL,agent TEXT NOT NULL,tag TEXT NOT NULL,result TEXT NOT NULL,state TEXT NOT NULL,opened TEXT NOT NULL,closed TEXT NOT NULL,data TEXT NOT NULL)')
  c.execute('CREATE TABLE IF NOT EXISTS nac_contacts_events (id TEXT PRIMARY KEY,point_id TEXT NOT NULL,actor_email TEXT NOT NULL,actor_name TEXT NOT NULL,outcome TEXT NOT NULL,note TEXT NOT NULL,day TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,UNIQUE(actor_email,id))')
  c.execute('CREATE TABLE IF NOT EXISTS nac_contacts_votes (point_id TEXT NOT NULL,email TEXT NOT NULL,outcome TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,PRIMARY KEY(point_id,email))')
  c.execute('CREATE TABLE IF NOT EXISTS nac_contacts_imports (id TEXT PRIMARY KEY,email TEXT NOT NULL,filename TEXT NOT NULL,digest TEXT NOT NULL,plan TEXT NOT NULL,revision INTEGER NOT NULL,created DOUBLE PRECISION NOT NULL,committed DOUBLE PRECISION NOT NULL)')
  c.execute('CREATE INDEX IF NOT EXISTS nac_contacts_point_person ON nac_contacts_points(person_id)');c.execute('CREATE INDEX IF NOT EXISTS nac_contacts_point_number ON nac_contacts_points(number)');c.execute('CREATE INDEX IF NOT EXISTS nac_contacts_source_point ON nac_contacts_sources(point_id,opened)');c.execute('CREATE INDEX IF NOT EXISTS nac_contacts_event_point ON nac_contacts_events(point_id,created)');c.execute('CREATE INDEX IF NOT EXISTS nac_contacts_search ON nac_contacts_people(search)')
def grants(server,env,user):
 import module_permissions
 has=module_permissions.has(user,server.connect,'nac');active=server.session(env) if has else None;admin=bool(has and active)
 # Future rollout is explicit; no membership or existing admin grant is changed.
 team=False
 if os.environ.get('AGENDA_NAC_ACCESS','admin').lower()=='nac':
  import nac_addon
  team=user['email'] in {p['email'] for p in nac_addon.roster(server.connect)}
 return {'allowed':admin or team,'admin':admin,'needsPassword':has and not active,'csrf':active[1] if admin else user.get('csrf',''),'mode':'admin' if os.environ.get('AGENDA_NAC_ACCESS','admin').lower()!='nac' else 'nac'}
def record(c,id):
 row=c.execute('SELECT id,name,search,kind,oab,note,version FROM nac_contacts_people WHERE id=?',(id,)).fetchone();require(row,'Cadastro não encontrado.',404);return dict(zip(('id','name','search','kind','oab','note','version'),row))
def point(c,id):
 row=c.execute('SELECT id,person_id,canonical,raw,number,quality,reason,note,version,outcome,actor,assessed,day FROM nac_contacts_points WHERE id=?',(id,)).fetchone();require(row,'Contato não encontrado.',404);return dict(zip(('id','personId','canonical','raw','number','quality','reason','note','version','outcome','actor','assessed','day'),row))
def filters(q):
 value=parser.norm(q.get('q',[''])[0][:150]);kind=q.get('kind',['all'])[0];status=q.get('status',['all'])[0];where=[];params=[]
 if value:
  digits=re.sub(r'\D','',value)
  pattern='%'+value.replace('!','!!').replace('%','!%').replace('_','!_')+'%'
  where.append("(p.search LIKE ? ESCAPE '!' OR LOWER(p.oab) LIKE ? ESCAPE '!'"+(" OR EXISTS (SELECT 1 FROM nac_contacts_points f WHERE f.person_id=p.id AND f.number LIKE ?)" if len(digits)>=3 else '')+')');params.extend((pattern,pattern))
  if len(digits)>=3:params.append('%'+digits+'%')
 if kind in KINDS:where.append('p.kind=?');params.append(kind)
 checks={'positive':"f.outcome IN ('responded','confirmed')",'no_response':"f.outcome='no_response'",'avoid':"f.outcome IN ('wrong_number','blocked')",'review':"f.quality<>'compatible'",'unverified':"f.outcome IN ('unverified','reopen')"}
 if status in checks:where.append('EXISTS (SELECT 1 FROM nac_contacts_points f WHERE f.person_id=p.id AND '+checks[status]+')')
 return (' WHERE '+' AND '.join(where) if where else ''),params
def catalog(connect,q):
 try:offset=max(0,min(100000,int(q.get('offset',['0'])[0])))
 except ValueError:raise Problem('Página inválida.')
 where,params=filters(q)
 with connect() as c:
  revision=c.execute('SELECT revision FROM nac_contacts_meta').fetchone()[0];total=c.execute('SELECT COUNT(*) FROM nac_contacts_people p'+where,tuple(params)).fetchone()[0]
  rows=c.execute("SELECT p.id,p.name,p.kind,p.oab,p.version,(SELECT COUNT(*) FROM nac_contacts_points x WHERE x.person_id=p.id),(SELECT COUNT(*) FROM nac_contacts_points x WHERE x.person_id=p.id AND x.outcome IN ('responded','confirmed')),(SELECT COUNT(*) FROM nac_contacts_points x WHERE x.person_id=p.id AND x.outcome IN ('wrong_number','blocked')),(SELECT MAX(x.assessed) FROM nac_contacts_points x WHERE x.person_id=p.id) FROM nac_contacts_people p"+where+' ORDER BY CASE WHEN p.kind=\'unknown\' THEN 1 ELSE 0 END,p.search,p.id LIMIT 24 OFFSET ?',(*params,offset)).fetchall()
  stats=dict(zip(('people','lawyers','pending'),c.execute("SELECT COUNT(*),SUM(CASE WHEN kind='lawyer' THEN 1 ELSE 0 END),SUM(CASE WHEN kind IN ('unknown','pending','lawyer_hint') THEN 1 ELSE 0 END) FROM nac_contacts_people").fetchone()))
  stats.update(dict(zip(('points','compatible','positive','avoid','noResponse'),c.execute("SELECT COUNT(*),SUM(CASE WHEN quality='compatible' THEN 1 ELSE 0 END),SUM(CASE WHEN outcome IN ('confirmed','responded') THEN 1 ELSE 0 END),SUM(CASE WHEN outcome IN ('blocked','wrong_number') THEN 1 ELSE 0 END),SUM(CASE WHEN outcome='no_response' THEN 1 ELSE 0 END) FROM nac_contacts_points").fetchone())));stats['sourceRows']=c.execute('SELECT COUNT(*) FROM nac_contacts_sources').fetchone()[0]
 phone_previews={};negative_counts={}
 with connect() as c:
  ids=[r[0] for r in rows]
  if ids:
   phones=c.execute('SELECT person_id,number,raw,outcome FROM nac_contacts_points WHERE person_id IN ('+','.join('?' for _ in ids)+') ORDER BY assessed DESC,created,id',tuple(ids)).fetchall()
   for pid,number,raw,outcome in phones:
    phone_previews.setdefault(pid,[]).append({'number':number or raw,'outcome':outcome})
    if outcome in ('no_response','wrong_number','blocked'):negative_counts[pid]=negative_counts.get(pid,0)+1
 return {'revision':revision,'total':total,'offset':offset,'limit':24,'items':[{**dict(zip(('id','name','kind','oab','version','points','positive','avoid','assessed'),r)),'phones':phone_previews.get(r[0],[])[:4],'morePhones':max(0,len(phone_previews.get(r[0],[]))-4),'negative':negative_counts.get(r[0],0)} for r in rows],'stats':{k:v or 0 for k,v in stats.items()}}
def detail(connect,id,source_offset=0):
 with connect() as c:
  person=record(c,id);points=[]
  for pid, in c.execute('SELECT id FROM nac_contacts_points WHERE person_id=? ORDER BY assessed DESC,created,id',(id,)).fetchall():
   p=point(c,pid);p['sourceCount']=c.execute('SELECT COUNT(*) FROM nac_contacts_sources WHERE point_id=?',(pid,)).fetchone()[0]
   p['sharedWith']=c.execute('SELECT COUNT(DISTINCT person_id) FROM nac_contacts_points WHERE number=? AND person_id<>?',(p['number'],id)).fetchone()[0] if p['number'] else 0
   votes=c.execute('SELECT outcome,COUNT(*) FROM nac_contacts_votes WHERE point_id=? GROUP BY outcome',(pid,)).fetchall();p['votes']={k:n for k,n in votes};points.append(p)
  events=c.execute('SELECT e.id,e.point_id,e.actor_name,e.outcome,e.note,e.day,e.created FROM nac_contacts_events e JOIN nac_contacts_points p ON p.id=e.point_id WHERE p.person_id=? ORDER BY e.created DESC,e.id DESC LIMIT 50',(id,)).fetchall()
  sources=c.execute('SELECT s.ticket,s.client,s.agent,s.tag,s.result,s.state,s.opened,s.closed,s.point_id FROM nac_contacts_sources s JOIN nac_contacts_points p ON p.id=s.point_id WHERE p.person_id=? ORDER BY s.opened DESC,s.id LIMIT 25 OFFSET ?',(id,source_offset)).fetchall();count=c.execute('SELECT COUNT(*) FROM nac_contacts_sources s JOIN nac_contacts_points p ON p.id=s.point_id WHERE p.person_id=?',(id,)).fetchone()[0]
  revision=c.execute('SELECT revision FROM nac_contacts_meta').fetchone()[0]
 return {'person':person,'points':points,'events':[dict(zip(('id','pointId','actor','outcome','note','day','created'),r)) for r in events],'sources':[dict(zip(('ticket','client','agent','tag','result','state','opened','closed','pointId'),r)) for r in sources],'sourceTotal':count,'sourceOffset':source_offset,'revision':revision}
def import_preview(connect,user,p):
 name=text(p,'filename',200);encoded=p.get('file','');require(isinstance(encoded,str) and 0<len(encoded)<17_000_000,'Use um arquivo de até 12 MB.')
 try:raw=base64.b64decode(encoded,validate=True)
 except (ValueError,TypeError):raise Problem('Arquivo inválido.')
 try:plan=parser.prepare(name,raw)
 except ValueError as e:raise Problem(str(e))
 now=time.time();identifier=secrets.token_urlsafe(24)
 with connect() as c:
  revision=c.execute('SELECT revision FROM nac_contacts_meta').fetchone()[0]
  # Import previews are private to the actor and expire. Committed previews retain only their summary.
  c.execute('DELETE FROM nac_contacts_imports WHERE committed=0 AND created<?',(now-3600,))
  c.execute('INSERT INTO nac_contacts_imports VALUES (?,?,?,?,?,?,?,?)',(identifier,user['email'],name,hashlib.sha256(raw).hexdigest(),dumps(plan),revision,now,0))
 return {'id':identifier,'summary':plan['summary'],'revision':revision,'filename':name,'sample':[{'name':r['name'],'kind':r['kind']} for r in plan['people'][:5]],'mode':'merge','warning':'A importação acrescenta o histórico, sem substituir confirmações, notas ou outros contatos. Nomes e respostas precisam de conferência humana.'}
def insert_person(c,who,now):
 c.execute('INSERT INTO nac_contacts_people VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT (id) DO NOTHING',(who['id'],who['name'],parser.norm(who['name']),who['kind'],'','',1,now,now))
def insert_point(c,p,now):
 c.execute('INSERT INTO nac_contacts_points VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT (id) DO NOTHING',(p['id'],p['personId'],p['key'],p['raw'],p['number'],p['quality'],p['reason'],'',1,'unverified','',0,'',now,now))
def import_commit(connect,user,p):
 identifier=text(p,'id',120)
 with connect() as c:
  lock(c);r=c.execute('SELECT email,plan,revision,created,committed FROM nac_contacts_imports WHERE id=?',(identifier,)).fetchone();require(r and r[0]==user['email'],'Prévia não encontrada.',404)
  if r[4]:return {'ok':True,'repeated':True,'summary':json.loads(r[1])}
  require(time.time()-r[3]<3600,'A prévia expirou. Analise o arquivo novamente.',409);revision=c.execute('SELECT revision FROM nac_contacts_meta').fetchone()[0];require(p.get('revision')==r[2]==revision,'A agenda mudou. Analise a planilha novamente antes de confirmar.',409);require(p.get('confirm') is True,'Confirme a importação.')
  plan=json.loads(r[1]);now=time.time();before=c.execute('SELECT COUNT(*) FROM nac_contacts_sources').fetchone()[0]
  people_rows=[(w['id'],w['name'],parser.norm(w['name']),w['kind'],'','',1,now,now) for w in plan['people']]
  # Reuse a manually added phone at the same person; stable imported IDs take
  # precedence so an admin's later reassignment is never undone by reimport.
  existing=c.execute('SELECT id,person_id,canonical FROM nac_contacts_points').fetchall()
  known_ids={r[0] for r in existing};by_pair={(r[1],r[2]):r[0] for r in existing}
  point_map={w['id']:(w['id'] if w['id'] in known_ids else by_pair.get((w['personId'],w['key']),w['id'])) for w in plan['points']}
  point_rows=[(w['id'],w['personId'],w['key'],w['raw'],w['number'],w['quality'],w['reason'],'',1,'unverified','',0,'',now,now) for w in plan['points'] if point_map[w['id']]==w['id']]
  for table,records,width in [('nac_contacts_people',people_rows,9),('nac_contacts_points',point_rows,15)]:
   for start in range(0,len(records),200):
    batch=records[start:start+200];c.execute('INSERT INTO '+table+' VALUES '+','.join(['('+','.join(['?']*width)+')']*len(batch))+' ON CONFLICT (id) DO NOTHING',tuple(v for row in batch for v in row))
  rows=[(r['id'],point_map[r['pointId']],identifier,r['ticket'],r['client'],r['agent'],r['tag'],r['result'],r['state'],r['opened'],r['closed'],dumps(r['data'])) for r in plan['rows']]
  for i in range(0,len(rows),200):
   batch=rows[i:i+200];c.execute('INSERT INTO nac_contacts_sources VALUES '+','.join(['('+','.join(['?']*12)+')']*len(batch))+' ON CONFLICT (id) DO NOTHING',tuple(v for row in batch for v in row))
  added=c.execute('SELECT COUNT(*) FROM nac_contacts_sources').fetchone()[0]-before;summary={**plan['summary'],'addedRows':added};bump(c);c.execute('UPDATE nac_contacts_imports SET committed=?,plan=? WHERE id=?',(now,dumps(summary),identifier))
 return {'ok':True,'summary':summary,'revision':revision+1}
def event(connect,user,p):
 pid=text(p,'pointId',100);event_id=text(p,'event',100);outcome=text(p,'outcome',30);note=text(p,'note',1500);day=text(p,'day',10)
 require(re.fullmatch(r'[A-Za-z0-9_-]{20,100}',event_id),'Reabra o formulário para registrar.');require(outcome in OUTCOMES,'Escolha uma avaliação válida.')
 require(re.fullmatch(r'\d{4}-\d{2}-\d{2}',day),'Informe uma data no formato ano-mês-dia.')
 try:parsed=date.fromisoformat(day)
 except ValueError:raise Problem('Informe a data do contato.')
 require(parsed<=datetime.now(TZ).date() and parsed.year>=2000,'Use uma data válida, até hoje.')
 if outcome in ('wrong_number','blocked','reopen','note'):require(len(note)>=5,'Registre o motivo ou uma observação com ao menos cinco caracteres.')
 with connect() as c:
  lock(c);current=point(c,pid);old=c.execute('SELECT actor_email,point_id FROM nac_contacts_events WHERE id=?',(event_id,)).fetchone()
  if old:require(old==(user['email'],pid),'Identificador já utilizado.',409);return {'ok':True,'repeated':True,'personId':current['personId']}
  if current['outcome'] in ('wrong_number','blocked'):require(outcome in ('reopen','note'),'Contato não recomendado. Reavalie com um motivo antes de marcar como utilizável.',409)
  now=time.time();c.execute('INSERT INTO nac_contacts_events VALUES (?,?,?,?,?,?,?,?)',(event_id,pid,user['email'],short(user.get('name')),outcome,note,day,now))
  if outcome in VERDICTS:
   c.execute('INSERT INTO nac_contacts_votes VALUES (?,?,?,?) ON CONFLICT (point_id,email) DO UPDATE SET outcome=excluded.outcome,created=excluded.created',(pid,user['email'],outcome,now));c.execute('UPDATE nac_contacts_points SET outcome=?,actor=?,assessed=?,day=?,updated=? WHERE id=?',(outcome,short(user.get('name')),now,day,now,pid))
  bump(c)
 return {'ok':True,'personId':current['personId']}
def edit_person(connect,user,p):
 id=text(p,'id',100);name=text(p,'name',180);oab=text(p,'oab',100);note=text(p,'note',1500);kind=text(p,'kind',30);require(name and kind in KINDS,'Informe o nome e a classificação.')
 with connect() as c:
  lock(c);who=record(c,id);require(p.get('version')==who['version'],'Este cadastro mudou. Atualize antes de editar.',409)
  c.execute('UPDATE nac_contacts_people SET name=?,search=?,kind=?,oab=?,note=?,version=version+1,updated=? WHERE id=?',(name,parser.norm(name),kind,oab,note,time.time(),id));bump(c)
 return {'ok':True,'personId':id}
def add_contact(connect,user,p):
 name=text(p,'name',180);raw=text(p,'number',100);kind=text(p,'kind',30) or 'lawyer';note=text(p,'note',1500);existing=text(p,'personId',100);require(raw and (existing or name),'Informe nome e número.');require(kind in KINDS,'Classificação inválida.');phone=parser.phone(raw);now=time.time()
 with connect() as c:
  lock(c)
  if existing:who=record(c,existing);person_id=who['id']
  else:
   # A manual new record is distinct; names alone do not prove identity.
   person_id=secrets.token_hex(20);insert_person(c,{'id':person_id,'name':name,'kind':kind},now)
  found=c.execute('SELECT id FROM nac_contacts_points WHERE person_id=? AND canonical=?',(person_id,phone['key'])).fetchone();require(not found,'Esse contato já está vinculado a este cadastro.',409)
  pid=secrets.token_hex(20);insert_point(c,{**phone,'id':pid,'personId':person_id},now)
  if note:c.execute('UPDATE nac_contacts_points SET note=? WHERE id=?',(note,pid))
  bump(c)
 return {'ok':True,'personId':person_id,'pointId':pid}
def reassign(connect,user,p):
 pid=text(p,'pointId',100);target=text(p,'targetId',100)
 with connect() as c:
  lock(c);contact=point(c,pid);record(c,target);require(p.get('version')==contact['version'],'O contato mudou. Atualize antes de vincular.',409)
  duplicate=c.execute('SELECT id FROM nac_contacts_points WHERE person_id=? AND canonical=? AND id<>?',(target,contact['canonical'],pid)).fetchone();require(not duplicate,'O cadastro de destino já contém esse contato. Confira os dois históricos antes de consolidar.',409)
  c.execute('UPDATE nac_contacts_points SET person_id=?,version=version+1,updated=? WHERE id=?',(target,time.time(),pid));bump(c)
 return {'ok':True,'personId':target}
def reply(start,code,obj=None,raw=None,mime='application/json; charset=utf-8',extra=None):
 body=raw if raw is not None else dumps(obj or {}).encode();start(str(code)+' '+{200:'OK',302:'Found',400:'Bad Request',401:'Unauthorized',403:'Forbidden',404:'Not Found',405:'Method Not Allowed',409:'Conflict',413:'Payload Too Large',500:'Internal Server Error'}[code],[('Content-Type',mime),('Content-Length',str(len(body))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('X-Frame-Options','SAMEORIGIN'),('Referrer-Policy','same-origin')]+(extra or []));return [body]
def handle(env,start,server):
 try:
  path=env.get('PATH_INFO','');method=env.get('REQUEST_METHOD','GET');q=parse_qs(env.get('QUERY_STRING',''));user=server.sso_auth.current(env,server.connect)
  if not user:return reply(start,302,extra=[('Location','/')]) if path.rstrip('/')=='/nac/agenda' else reply(start,401,{'error':'Entre na Central para continuar.'})
  access=grants(server,env,user)
  if path=='/api/nac/contacts/access':return reply(start,200,{k:access[k] for k in ('allowed','admin','needsPassword','mode')}) if method=='GET' else reply(start,405)
  require(access['allowed'],'Agenda disponível apenas na visão administrativa do NAC. Entre em Administrar na Central.',403)
  if path.rstrip('/')=='/nac/agenda':
   require(method=='GET','Método não permitido.',405)
   page=(ROOT/'index.html').read_text().replace('/*__STYLE__*/',(ROOT/'style.css').read_text()).replace('/*__SCRIPT__*/',(ROOT/'app.js').read_text());return reply(start,200,raw=page.encode(),mime='text/html; charset=utf-8')
  if method=='GET':
   if path=='/api/nac/contacts/changes':
    with server.connect() as c:revision=c.execute('SELECT revision FROM nac_contacts_meta').fetchone()[0]
    return reply(start,200,{'revision':revision,'unchanged':q.get('revision',[''])[0]==str(revision)})
   if path=='/api/nac/contacts/catalog':return reply(start,200,{**catalog(server.connect,q),'access':{'admin':access['admin'],'csrf':access['csrf']},'user':{'name':short(user.get('name')),'email':user['email']},'today':datetime.now(TZ).date().isoformat()})
   if path=='/api/nac/contacts/person':return reply(start,200,detail(server.connect,q.get('id',[''])[0],max(0,min(100000,int(q.get('offset',['0'])[0])))))
   return reply(start,404,{'error':'Endereço não encontrado.'})
  require(method=='POST','Método não permitido.',405)
  require(env.get('HTTP_ORIGIN')==server.PUBLIC_URL and access['csrf'] and hmac.compare_digest(env.get('HTTP_X_CSRF_TOKEN',''),access['csrf']),'Sessão ou origem inválida. Atualize a agenda.',403)
  size=int(env.get('CONTENT_LENGTH') or 0);require(0<size<=18_000_000 and 'application/json' in env.get('CONTENT_TYPE',''),'Envio inválido ou acima do limite.',413)
  p=json.loads(env['wsgi.input'].read(size));require(isinstance(p,dict),'Dados inválidos.')
  if path=='/api/nac/contacts/event':out=event(server.connect,user,p)
  else:
   require(access['admin'],'Somente o admin NAC pode cadastrar, editar, vincular ou importar.',403)
   if path=='/api/nac/contacts/import-preview':out=import_preview(server.connect,user,p)
   elif path=='/api/nac/contacts/import-commit':out=import_commit(server.connect,user,p)
   elif path=='/api/nac/contacts/person-save':out=edit_person(server.connect,user,p)
   elif path=='/api/nac/contacts/add':out=add_contact(server.connect,user,p)
   elif path=='/api/nac/contacts/reassign':out=reassign(server.connect,user,p)
   else:raise Problem('Endereço não encontrado.',404)
  return reply(start,200,out)
 except Problem as e:return reply(start,e.code,{'error':str(e)})
 except (ValueError,TypeError,KeyError,UnicodeError):return reply(start,400,{'error':'Confira os dados enviados.'})
 except Exception:
  logging.exception('Falha na agenda NAC');return reply(start,500,{'error':'Não foi possível concluir. Atualize para conferir antes de repetir.'})

def navigation():return """(()=>{const add=()=>{if(document.getElementById('nacContactsButton'))return;fetch('/api/nac/contacts/access',{credentials:'same-origin',cache:'no-store'}).then(r=>r.ok?r.json():null).then(a=>{if(!a?.allowed)return;const reference=document.getElementById('importSheet')||document.getElementById('register');if(!reference)return;const link=document.createElement('a');link.id='nacContactsButton';link.className='btn';link.href='/nac/agenda';link.textContent='▣ Agenda de contatos';link.style.cssText='display:inline-flex;align-items:center;gap:8px;text-decoration:none;border-color:#c4b1dc;color:#664580';reference.before(link)}).catch(()=>{})};if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',add,{once:true});else add()})();"""
