"""POPs compartilhados: versões, revisão, ciência, progresso e anexos no banco existente."""
import json,time,secrets,hashlib,base64,re,unicodedata
from datetime import date,datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urlsplit
import module_permissions,users_directory
from pops_docx import parse,uid,image_mime,MAX_FILE
ROOT=Path(__file__).parent/'pops'
TZ=ZoneInfo('America/Sao_Paulo')
class Problem(Exception):
 def __init__(self,message,code=400):super().__init__(message);self.code=code

def dumps(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def norm(s):return ' '.join(''.join(c for c in unicodedata.normalize('NFD',str(s or '').lower()) if not unicodedata.combining(c)).split())
def short(s):
 w=str(s or '').split('|')[0].split();return ' '.join([w[0],w[-1]] if len(w)>1 else w).title()
def text(v,limit=5000):
 if not isinstance(v,str) or len(v)>limit:raise Problem('Confira os textos e os limites dos campos.')
 return v.strip()
def nowdate():return datetime.now(TZ).date().isoformat()
def directory(c):return [u for u in users_directory.list_users(c) if u.get('active',True) and u.get('email')]
def role(identity,connect):return bool(module_permissions.has(identity,connect,'pops'))
def lock(c):c.execute('LOCK TABLE cj_pops_meta IN EXCLUSIVE MODE' if hasattr(c,'connection') else 'BEGIN IMMEDIATE')
def bump(c):c.execute('UPDATE cj_pops_meta SET revision=revision+1 WHERE id=1')
def audit(c,pop,actor,event,detail):c.execute('INSERT INTO cj_pops_audit VALUES (?,?,?,?,?,?)',(uid(),pop,actor,event,dumps(detail),time.time()))
def nuclei(c):return {r[0]:{'id':r[0],'name':r[1],'editors':json.loads(r[2]),'reviewers':json.loads(r[3])} for r in c.execute('SELECT id,name,editors,reviewers FROM cj_pops_nuclei ORDER BY name').fetchall()}
def rights(nucleus,user,admin):
 email=user['email'].lower();return {'edit':admin or email in nucleus['editors'],'review':admin or email in nucleus['reviewers']}
def require(condition,message='Seu perfil não tem permissão para esta operação.',code=403):
 if not condition:raise Problem(message,code)
def getdoc(c,identifier):
 row=c.execute('SELECT id,published_id,working_id,revision,archived FROM cj_pops_documents WHERE id=?',(identifier,)).fetchone()
 if not row:raise Problem('POP não encontrado.',404)
 return dict(zip(('id','published','working','revision','archived'),row))
def getver(c,identifier):
 row=c.execute('SELECT id,pop_id,number,status,nucleus,data,author,created,reviewer,reviewed,comment FROM cj_pops_versions WHERE id=?',(identifier,)).fetchone()
 if not row:raise Problem('Versão não encontrada.',404)
 out=dict(zip(('id','pop','number','status','nucleus','content','author','created','reviewer','reviewed','comment'),row));out['content']=json.loads(out['content']);return out

def summary(v):return {k:v.get(k) for k in ('code','title','nucleus','objective','systems','keywords','owner','reviewDue','readingRequired','requiredEmails','readingAudience','changeSummary')}
def searchable(v):return norm(' '.join([v['code'],v['title'],v['objective'],' '.join(v['systems']),' '.join(v['keywords'])]+[s['title']+' '+' '.join(b.get('text',b.get('caption','')) for b in s['blocks']) for s in v['sections']]))
def insertver(c,pop,num,content,author):
 identifier=uid();c.execute('INSERT INTO cj_pops_versions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(identifier,pop,num,'draft',content['nucleus'],dumps(content),dumps(summary(content)),searchable(content),author,time.time(),' ',0,'',hashlib.sha256(dumps(content).encode()).hexdigest()));return identifier

def putfile(c,pop,raw,name,mime):
 identifier=uid();c.execute('INSERT INTO cj_pops_files VALUES (?,?,?,?,?,?,?)',(identifier,pop,name,mime,base64.b64encode(raw).decode(),hashlib.sha256(raw).hexdigest(),len(raw)));return identifier

def blank(nucleus,user):return {'code':'','title':'Novo procedimento','nucleus':nucleus,'objective':'','systems':[],'keywords':[],'owner':user['email'],'reviewDue':'','changeSummary':'Primeira versão','readingRequired':False,'requiredEmails':[],'readingAudience':'selected','quickLinks':[],'quizRequired':False,'quiz':[],'issues':[],'sourceFile':'','attachments':[],'sections':[{'id':uid(),'title':'Primeira etapa','blocks':[{'id':uid(),'type':'text','text':''}]}]}

def imported(c,pop,raw,name,nucleus,user,seed=False):
 parsed=parse(raw,name,seed);v=blank(nucleus,user);v['sourceFile']=putfile(c,pop,raw,name,'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
 for a in parsed['assets']:c.execute('INSERT INTO cj_pops_files VALUES (?,?,?,?,?,?,?)',(a['id'],pop,a['name'],a['mime'],base64.b64encode(a['raw']).decode(),hashlib.sha256(a['raw']).hexdigest(),len(a['raw'])))
 v['title']=Path(name).stem[:180];v['sections']=parsed['sections'];v['issues']=[{'text':t,'resolved':False,'note':''} for t in parsed['warnings']]+[{'text':'Conferir se textos, tabelas, imagens e caminhos foram importados corretamente a partir do Word.','resolved':False,'note':''}]
 if seed:
  v.update(title='Elaboração de Procurações e Substabelecimentos',objective='Definir o fluxo para a elaboração de Procurações e Substabelecimentos, garantindo padronização e eficiência no processo.',systems=['GLPI','Lexio','Teams'],keywords=['procuração','substabelecimento','assinatura','unidade de faturamento','financeiro','modelos'],owner='',changeSummary='Importação inicial do POP da Coordenação para validação.')
  v['issues'] += [{'text':t,'resolved':False,'note':''} for t in ['O cabeçalho original menciona Agendamento de Prazos, mas o conteúdo é de Procurações e Substabelecimentos. Confirmar a identificação correta.','O original menciona cinco opções de tipo de contrato, mas lista quatro itens. Conferir na Lexio e ajustar o texto.','Definir código, responsável e data da próxima revisão. A data 21/06/2024 do cabeçalho não foi tratada como aprovação desta versão.']]
  v['quiz']=[{'question':'Qual é o prazo indicado para elaboração de documentos do Consultivo?','options':['24 horas','48 horas','7 dias'],'correct':0,'explanation':'O POP enviado indica 24h para o Consultivo.'},{'question':'Qual é o prazo indicado para o Contencioso?','options':['12 horas','48 horas','30 dias'],'correct':1,'explanation':'O POP enviado indica 48h para o Contencioso.'},{'question':'Em pedido exclusivo de substabelecimento, qual documento deve ser verificado?','options':['A procuração anexada pelo solicitante','Somente o e-mail','Somente a agenda'],'correct':0,'explanation':'O documento orienta verificar a procuração anexada pelo solicitante.'}]
 return v

def setup(connect):
 module_permissions.register('pops','POPs e Conhecimento')
 with connect() as c:
  for sql in [
   'CREATE TABLE IF NOT EXISTS cj_pops_meta (id INTEGER PRIMARY KEY,revision INTEGER NOT NULL)',
   'CREATE TABLE IF NOT EXISTS cj_pops_nuclei (id TEXT PRIMARY KEY,name TEXT NOT NULL,editors TEXT NOT NULL,reviewers TEXT NOT NULL)',
   'CREATE TABLE IF NOT EXISTS cj_pops_documents (id TEXT PRIMARY KEY,published_id TEXT,working_id TEXT,revision INTEGER NOT NULL,archived INTEGER NOT NULL)',
   'CREATE TABLE IF NOT EXISTS cj_pops_versions (id TEXT PRIMARY KEY,pop_id TEXT NOT NULL,number INTEGER NOT NULL,status TEXT NOT NULL,nucleus TEXT NOT NULL,data TEXT NOT NULL,summary TEXT NOT NULL,search_text TEXT NOT NULL,author TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,reviewer TEXT NOT NULL,reviewed DOUBLE PRECISION NOT NULL,comment TEXT NOT NULL,checksum TEXT NOT NULL,UNIQUE(pop_id,number))',
   'CREATE TABLE IF NOT EXISTS cj_pops_files (id TEXT PRIMARY KEY,pop_id TEXT NOT NULL,name TEXT NOT NULL,mime TEXT NOT NULL,content TEXT NOT NULL,sha TEXT NOT NULL,size INTEGER NOT NULL)',
   'CREATE TABLE IF NOT EXISTS cj_pops_audit (id TEXT PRIMARY KEY,pop_id TEXT NOT NULL,actor TEXT NOT NULL,event TEXT NOT NULL,detail TEXT NOT NULL,created DOUBLE PRECISION NOT NULL)',
   'CREATE TABLE IF NOT EXISTS cj_pops_reads (version_id TEXT NOT NULL,email TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,PRIMARY KEY(version_id,email))',
   'CREATE TABLE IF NOT EXISTS cj_pops_progress (version_id TEXT NOT NULL,email TEXT NOT NULL,data TEXT NOT NULL,revision INTEGER NOT NULL,updated DOUBLE PRECISION NOT NULL,PRIMARY KEY(version_id,email))',
   'CREATE TABLE IF NOT EXISTS cj_pops_csrf (token_hash TEXT PRIMARY KEY,email TEXT NOT NULL,expires DOUBLE PRECISION NOT NULL)',
   'CREATE TABLE IF NOT EXISTS cj_pops_deletions (pop_id TEXT PRIMARY KEY,title TEXT NOT NULL,actor TEXT NOT NULL,note TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,version_count INTEGER NOT NULL)',
   'CREATE TABLE IF NOT EXISTS cj_pops_visits (event_id TEXT NOT NULL,email TEXT NOT NULL,pop_id TEXT NOT NULL,version_id TEXT NOT NULL,name TEXT NOT NULL,created DOUBLE PRECISION NOT NULL,day TEXT NOT NULL,preview INTEGER NOT NULL,PRIMARY KEY(email,event_id))',
   'CREATE INDEX IF NOT EXISTS cj_pops_visit_pop ON cj_pops_visits(pop_id,email,created)',
   'CREATE INDEX IF NOT EXISTS cj_pops_version_pop ON cj_pops_versions(pop_id)',
   'CREATE INDEX IF NOT EXISTS cj_pops_audit_pop ON cj_pops_audit(pop_id,created)',
   'CREATE INDEX IF NOT EXISTS cj_pops_file_pop ON cj_pops_files(pop_id)']:
   c.execute(sql)
  c.execute('INSERT INTO cj_pops_meta VALUES (1,1) ON CONFLICT (id) DO NOTHING')
 with connect() as c:
  lock(c)
  # One-time seed. A new deployment never restores or replaces edited content.
  if c.execute('SELECT id FROM cj_pops_documents WHERE id=?',('coordenacao-procuracoes-subs',)).fetchone() or c.execute('SELECT pop_id FROM cj_pops_deletions WHERE pop_id=?',('coordenacao-procuracoes-subs',)).fetchone():return
  for identifier,name in [('coordenacao','Coordenação'),('nac','NAC'),('pauta','Pauta'),('publicacoes','Publicações'),('cadastro','Cadastro'),('piscina','Tratamento de Piscina'),('correspondentes','Gestão de Correspondentes')]:c.execute('INSERT INTO cj_pops_nuclei VALUES (?,?,?,?) ON CONFLICT (id) DO NOTHING',(identifier,name,'[]','[]'))
  pop='coordenacao-procuracoes-subs';content=imported(c,pop,(ROOT/'coordenacao-original.docx').read_bytes(),'POP.CJ.COORD - Elaboração de Procurações e Subs.docx','coordenacao',{'email':'importacao-inicial'},True)
  ver=insertver(c,pop,1,content,'importacao-inicial');c.execute('INSERT INTO cj_pops_documents VALUES (?,?,?,1,0)',(pop,None,ver));audit(c,pop,'importacao-inicial','imported',{'source':'POP da Coordenação','status':'draft'});bump(c)

def validate(v,c,pop,complete=False):
 if not isinstance(v,dict):raise Problem('Conteúdo inválido.')
 out={k:text(v.get(k,''),limit) for k,limit in [('code',80),('title',180),('nucleus',80),('objective',6000),('owner',200),('reviewDue',10),('changeSummary',3000)]}
 require(out['nucleus'] in nuclei(c),'Núcleo inválido.',400)
 if out['reviewDue']:
  try:date.fromisoformat(out['reviewDue'])
  except ValueError:raise Problem('Informe uma data de revisão válida.')
 active={u['email'].lower() for u in directory(c)}
 if out['owner'] and out['owner'] not in active:raise Problem('Escolha um responsável ativo no diretório.')
 for field,limit,size in [('systems',20,80),('keywords',40,80),('requiredEmails',500,200)]:
  values=v.get(field,[])
  if not isinstance(values,list) or len(values)>limit:raise Problem('Lista inválida: '+field)
  out[field]=list(dict.fromkeys(text(t,size) for t in values if t))
 if any(e not in active for e in out['requiredEmails']):raise Problem('O público de leitura deve conter somente usuários ativos.')
 out['readingRequired']=v.get('readingRequired') is True;out['quizRequired']=v.get('quizRequired') is True
 audience=v.get('readingAudience','selected' if out['requiredEmails'] else 'all')
 if audience not in ('all','selected'):raise Problem('Escolha quem deve confirmar a leitura.')
 out['readingAudience']=audience
 if audience=='all':out['requiredEmails']=[]
 links=v.get('quickLinks',[])
 if not isinstance(links,list) or len(links)>8:raise Problem('Use até oito atalhos por POP.')
 out['quickLinks']=[]
 for link in links:
  if not isinstance(link,dict):raise Problem('Atalho inválido.')
  label=text(link.get('label',''),80);url=text(link.get('url',''),2000)
  parsed=urlsplit(url)
  if not label or parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or any(c in url for c in ('\r','\n','\t')):raise Problem('Cada atalho precisa de nome e endereço HTTP ou HTTPS válido, sem credenciais.')
  out['quickLinks'].append({'label':label,'url':url})

 issues=v.get('issues',[])
 if not isinstance(issues,list) or len(issues)>30:raise Problem('Limite de 30 pendências de conferência.')
 out['issues']=[{'text':text(i.get('text',''),2000),'note':text(i.get('note',''),2000),'resolved':i.get('resolved') is True} for i in issues if isinstance(i,dict) and i.get('text')]
 sections=v.get('sections',[])
 if not isinstance(sections,list) or not 1<=len(sections)<=60:raise Problem('Use de 1 a 60 etapas.')
 out['sections']=[];ids=set();refs=set()
 for section in sections:
  if not isinstance(section,dict) or not isinstance(section.get('blocks'),list) or len(section['blocks'])>200:raise Problem('Etapa inválida ou com muitos blocos.')
  sid=text(section.get('id',''),80)
  if not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',sid) or sid in ids:raise Problem('Identificador de etapa repetido ou inválido.')
  ids.add(sid);blocks=[]
  for b in section['blocks']:
   if not isinstance(b,dict):raise Problem('Bloco inválido.')
   bid=text(b.get('id',''),80)
   if not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',bid) or bid in ids:raise Problem('Identificador de bloco repetido ou inválido.')
   ids.add(bid)
   if b.get('type')=='text':blocks.append({'id':bid,'type':'text','text':text(b.get('text',''),20000)})
   elif b.get('type')=='image':
    asset=text(b.get('asset',''),80);refs.add(asset);blocks.append({'id':bid,'type':'image','asset':asset,'caption':text(b.get('caption',''),600)})
   else:raise Problem('Tipo de bloco não suportado.')
  out['sections'].append({'id':sid,'title':text(section.get('title',''),180),'blocks':blocks})
 attachments=v.get('attachments',[])
 if not isinstance(attachments,list) or len(attachments)>30:raise Problem('Use no máximo 30 anexos.')
 out['attachments']=[{'id':text(a.get('id',''),80),'label':text(a.get('label','Anexo'),180)} for a in attachments if isinstance(a,dict)]
 out['sourceFile']=text(v.get('sourceFile',''),80)
 refs.update(a['id'] for a in out['attachments'])
 if out['sourceFile']:refs.add(out['sourceFile'])
 known={r[0] for r in c.execute('SELECT id FROM cj_pops_files WHERE pop_id=?',(pop,)).fetchall()}
 require(refs.issubset(known),'Uma imagem ou anexo não pertence a este POP.',400)
 questions=v.get('quiz',[])
 if not isinstance(questions,list) or len(questions)>8:raise Problem('Use até oito perguntas de compreensão.')
 out['quiz']=[]
 for q in questions:
  if not isinstance(q,dict) or not isinstance(q.get('options'),list) or not 2<=len(q['options'])<=5 or type(q.get('correct')) is not int or not 0<=q['correct']<len(q['options']):raise Problem('Confira as alternativas e a resposta correta da avaliação.')
  out['quiz'].append({'question':text(q.get('question',''),1000),'options':[text(o,600) for o in q['options']],'correct':q['correct'],'explanation':text(q.get('explanation',''),1500)})
 if len(dumps(out))>450000 or sum(len(s['blocks']) for s in out['sections'])>1200:raise Problem('Conteúdo muito extenso. Divida este procedimento.')
 if complete:
  if out['readingRequired'] and out['readingAudience']=='selected' and not out['requiredEmails']:raise Problem('Selecione ao menos um integrante para a leitura obrigatória ou escolha todos os integrantes.')
  if not all(out[k] for k in ('title','code','objective','owner','reviewDue','changeSummary')):raise Problem('Preencha título, código, objetivo, responsável, próxima revisão e resumo das mudanças.')
  if any(not s['title'] or not s['blocks'] or not any(b.get('text') or b.get('asset') for b in s['blocks']) for s in out['sections']):raise Problem('Todas as etapas precisam de título e conteúdo.')
  if any(not i['resolved'] or len(i['note'])<10 for i in out['issues']):raise Problem('Resolva as pendências de conferência e registre a conclusão em cada uma (mínimo de 10 caracteres).')
  if out['quizRequired'] and (not out['quiz'] or any(not q['question'] or any(not o for o in q['options']) for q in out['quiz'])):raise Problem('Preencha a avaliação ou desative a exigência de acerto.')
 return out

def can_see(doc,v,user,admin,ns):
 r=rights(ns[v['nucleus']],user,admin)
 return (not doc['archived'] and v['status'] in ('published','superseded')) or r['edit'] or r['review']
def file_refs(v):return {v.get('sourceFile','')}|{a['id'] for a in v.get('attachments',[])}|{b['asset'] for s in v['sections'] for b in s['blocks'] if b['type']=='image'}
def csrf(connect,user,cookie):
 digest=lambda t:hashlib.sha256(t.encode()).hexdigest()
 with connect() as c:
  if cookie and len(cookie)==64:
   row=c.execute('SELECT email,expires FROM cj_pops_csrf WHERE token_hash=?',(digest(cookie),)).fetchone()
   if row and row[0]==user['email'].lower() and row[1]>time.time():return cookie,False
  token=secrets.token_hex(32);c.execute('DELETE FROM cj_pops_csrf WHERE expires<?',(time.time(),));c.execute('INSERT INTO cj_pops_csrf VALUES (?,?,?)',(digest(token),user['email'].lower(),time.time()+8*3600));return token,True

def reading_required(content,email):
 if not content.get('readingRequired'):return False
 targets=content.get('requiredEmails',[]);audience=content.get('readingAudience') or ('selected' if targets else 'all')
 return audience=='all' or email.lower() in targets

def catalog(connect,user,admin,q='',nucleus='',mode='published'):
 with connect() as c:
  ns=nuclei(c);directory_cached=directory(c);revision=c.execute('SELECT revision FROM cj_pops_meta WHERE id=1').fetchone()[0];email=user['email'].lower();manage=admin or any(any(rights(n,user,admin).values()) for n in ns.values());items=[]
  selection='COALESCE(d.working_id,d.published_id)' if mode=='manage' else 'd.published_id'
  where='';params=[]
  if nucleus:where+=' AND v.nucleus=?';params.append(nucleus)
  for token in norm(q).split()[:12]:
   where+=" AND v.search_text LIKE ? ESCAPE '\\'";params.append('%'+token.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%')
  sql='SELECT d.id,d.revision,d.archived,d.published_id,d.working_id,v.id,v.number,v.status,v.nucleus,v.summary,v.reviewed FROM cj_pops_documents d JOIN cj_pops_versions v ON v.id='+selection+' WHERE 1=1'+where+' ORDER BY v.reviewed DESC,v.created DESC'
  mine={r[0] for r in c.execute('SELECT version_id FROM cj_pops_reads WHERE email=?',(email,)).fetchall()}
  for pid,rev,archived,published,working,vid,number,status,nid,raw,reviewed in c.execute(sql,tuple(params)).fetchall():
   access=rights(ns[nid],user,admin)
   if mode=='manage' and not any(access.values()):continue
   if mode!='manage' and archived:continue
   meta=json.loads(raw);required=reading_required(meta,email);meta.pop('requiredEmails',None)
   items.append({**meta,'id':pid,'version':vid,'number':number,'status':status,'revision':rev,'archived':bool(archived),'nucleusName':ns[nid]['name'],'published':published,'working':working,'required':required,'read':vid in mine,'reviewed':reviewed,'overdue':bool(meta['reviewDue'] and meta['reviewDue']<nowdate()),'access':access})
 return {'people':[{'email':u['email'],'name':short(u['name'])} for u in directory_cached] if manage else [],'revision':revision,'today':nowdate(),'user':{'name':short(user.get('name',email)),'email':email},'admin':admin,'isOwner':email==module_permissions.OWNER,'canManage':manage,'nuclei':[{'id':n['id'],'name':n['name'],**rights(n,user,admin)} for n in ns.values()],'items':items}

def detail(connect,user,admin,pop,version=''):
 with connect() as c:
  doc=getdoc(c,pop);ns=nuclei(c);v=getver(c,version or doc['published'] or doc['working']);require(v['pop']==pop and can_see(doc,v,user,admin,ns),'Esta versão não está disponível para seu perfil.');access=rights(ns[v['nucleus']],user,admin);content=json.loads(dumps(v['content']));privileged=any(access.values());names={u['email']:short(u['name']) for u in directory(c)}
  if not privileged:
   content['quiz']=[{k:value for k,value in q.items() if k!='correct'} for q in content['quiz']];content.pop('requiredEmails',None);content['issues']=[]
  progress=c.execute('SELECT data,revision FROM cj_pops_progress WHERE version_id=? AND email=?',(v['id'],user['email'].lower())).fetchone();read=c.execute('SELECT created FROM cj_pops_reads WHERE version_id=? AND email=?',(v['id'],user['email'].lower())).fetchone()
  versions=[]
  for vid,num,status,author,created,reviewer,reviewed,comment,raw in c.execute('SELECT id,number,status,author,created,reviewer,reviewed,comment,summary FROM cj_pops_versions WHERE pop_id=? ORDER BY number DESC',(pop,)).fetchall():
   if status not in ('published','superseded') and not privileged:continue
   versions.append({'id':vid,'number':num,'status':status,'author':names.get(author,short(author)),'created':created,'reviewer':names.get(reviewer,short(reviewer)),'reviewed':reviewed,'comment':comment,'changes':json.loads(raw)['changeSummary']})
  history=[{'actor':names.get(actor,short(actor)),'event':event,'detail':json.loads(raw),'created':stamp} for actor,event,raw,stamp in c.execute('SELECT actor,event,detail,created FROM cj_pops_audit WHERE pop_id=? ORDER BY created DESC LIMIT 60',(pop,)).fetchall()] if privileged else []
  refs=file_refs(v['content']);attachments=[{'id':fid,'name':name,'mime':mime,'size':size} for fid,name,mime,size in c.execute('SELECT id,name,mime,size FROM cj_pops_files WHERE pop_id=?',(pop,)).fetchall() if fid in refs]
  return {**doc,'version':{k:value for k,value in v.items() if k!='content'},'content':content,'nucleusName':ns[v['nucleus']]['name'],'ownerName':names.get(content['owner'],content['owner']),'access':access,'admin':admin,'progress':json.loads(progress[0]) if progress else [],'progressRevision':progress[1] if progress else 0,'readAt':read[0] if read else None,'versions':versions,'audit':history,'files':attachments,'requiredForMe':reading_required(v['content'],user['email'])}

def mutate(connect,user,admin,p):
 action=p.get('action');pop=text(p.get('id',''),80)
 with connect() as c:
  lock(c);doc=getdoc(c,pop);ns=nuclei(c);v=getver(c,doc['working'] or doc['published']);access=rights(ns[v['nucleus']],user,admin);require(any(access.values()))
  if type(p.get('revision')) is not int or p['revision']!=doc['revision']:raise Problem('Outra pessoa alterou este POP. Reabra a versão antes de continuar.',409)
  if action=='save':
   require(access['edit'] and doc['working']==v['id'] and v['status'] in ('draft','returned') and not doc['archived'],'Esta versão não está aberta para edição.')
   content=validate(p.get('content'),c,pop);require(content['nucleus']==v['nucleus'],'O núcleo de um POP existente não pode ser alterado por esta edição.',400)
   c.execute('UPDATE cj_pops_versions SET data=?,summary=?,search_text=?,status=?,checksum=?,author=? WHERE id=?',(dumps(content),dumps(summary(content)),searchable(content),'draft',hashlib.sha256(dumps(content).encode()).hexdigest(),user['email'],v['id']));audit(c,pop,user['email'],'saved',{'version':v['number']})
  elif action=='submit':
   require(access['edit'] and doc['working']==v['id'] and v['status'] in ('draft','returned') and not doc['archived'])
   validate(v['content'],c,pop,True);c.execute('UPDATE cj_pops_versions SET status=? WHERE id=?',('review',v['id']));audit(c,pop,user['email'],'submitted',{'version':v['number']})
  elif action in ('approve','return'):
   require(access['review'] and doc['working']==v['id'] and v['status']=='review' and not doc['archived'],'Não existe uma versão em revisão disponível para você.')
   note=text(p.get('note',''),3000)
   if len(note)<10:raise Problem('Registre a conclusão da revisão com pelo menos 10 caracteres.')
   if action=='approve':
    validate(v['content'],c,pop,True)
    require(p.get('contentChecked') is True and p.get('imagesChecked') is True and p.get('metadataChecked') is True,'Confirme as três verificações antes de aprovar.',400)
    if v['author']==user['email']:
     require(user['email'].lower()==module_permissions.OWNER and p.get('ownerException') is True and len(note)>=30,'O autor não aprova a própria versão. Designe outro revisor. O admin principal pode registrar uma exceção justificada (mínimo de 30 caracteres).')
    if doc['published']:c.execute('UPDATE cj_pops_versions SET status=? WHERE id=?',('superseded',doc['published']))
    c.execute('UPDATE cj_pops_versions SET status=?,reviewer=?,reviewed=?,comment=? WHERE id=?',('published',user['email'],time.time(),note,v['id']));c.execute('UPDATE cj_pops_documents SET published_id=?,working_id=NULL WHERE id=?',(v['id'],pop));audit(c,pop,user['email'],'published',{'version':v['number'],'note':note,'selfApprovalException':v['author']==user['email']})
   else:
    c.execute('UPDATE cj_pops_versions SET status=?,reviewer=?,reviewed=?,comment=? WHERE id=?',('returned',user['email'],time.time(),note,v['id']));audit(c,pop,user['email'],'returned',{'version':v['number'],'note':note})
  elif action=='revise':
   require(access['edit'] and not doc['working'] and doc['published'] and not doc['archived'],'Já existe uma revisão em andamento ou este POP não está publicado.')
   content=json.loads(dumps(v['content']));content['changeSummary']='';vid=insertver(c,pop,v['number']+1,content,user['email']);c.execute('UPDATE cj_pops_documents SET working_id=? WHERE id=?',(vid,pop));audit(c,pop,user['email'],'revision_started',{'version':v['number']+1})
  elif action=='delete':
   require(admin,'Somente um admin com permissão de POPs e sessão administrativa pode excluir procedimentos.')
   require(p.get('confirmation')=='EXCLUIR' and p.get('deleteAllVersions') is True,'Digite EXCLUIR e confirme a exclusão de todas as versões.',400)
   note=text(p.get('note',''),3000)
   if len(note)<10:raise Problem('Informe o motivo da exclusão com pelo menos 10 caracteres.')
   count=c.execute('SELECT COUNT(*) FROM cj_pops_versions WHERE pop_id=?',(pop,)).fetchone()[0]
   # Delete only records belonging to this POP, in the same locked transaction.
   c.execute('DELETE FROM cj_pops_reads WHERE version_id IN (SELECT id FROM cj_pops_versions WHERE pop_id=?)',(pop,))
   c.execute('DELETE FROM cj_pops_progress WHERE version_id IN (SELECT id FROM cj_pops_versions WHERE pop_id=?)',(pop,))
   c.execute('DELETE FROM cj_pops_visits WHERE pop_id=?',(pop,))
   c.execute('DELETE FROM cj_pops_files WHERE pop_id=?',(pop,))
   c.execute('DELETE FROM cj_pops_versions WHERE pop_id=?',(pop,))
   c.execute('DELETE FROM cj_pops_documents WHERE id=?',(pop,))
   c.execute('DELETE FROM cj_pops_audit WHERE pop_id=?',(pop,))
   # The compact deletion record also prevents the initial seed from returning on deploy.
   c.execute('INSERT INTO cj_pops_deletions VALUES (?,?,?,?,?,?)',(pop,v['content']['title'],user['email'],note,time.time(),count))
   audit(c,pop,user['email'],'deleted',{'title':v['content']['title'],'versions':count,'note':note})
   bump(c)
   return {'ok':True,'id':pop,'deleted':True,'versions':count}
  elif action in ('archive','restore'):
   require(admin,'Somente um admin com permissão de POPs pode arquivar ou restaurar.');note=text(p.get('note',''),3000)
   if len(note)<10:raise Problem('Informe o motivo com pelo menos 10 caracteres.')
   c.execute('UPDATE cj_pops_documents SET archived=? WHERE id=?',(1 if action=='archive' else 0,pop));audit(c,pop,user['email'],action,{'note':note})
  else:raise Problem('Operação inválida.')
  c.execute('UPDATE cj_pops_documents SET revision=revision+1 WHERE id=?',(pop,));bump(c)
 return {'ok':True,'id':pop,'revision':doc['revision']+1}

def create(connect,user,admin,p,raw=None,name=''):
 nid=text(p.get('nucleus',''),80)
 with connect() as c:
  lock(c);ns=nuclei(c);require(nid in ns and rights(ns[nid],user,admin)['edit']);pop=uid();existing=p.get('id')
  if existing:
   pop=text(existing,80);doc=getdoc(c,pop);old=getver(c,doc['published'] or doc['working']);require(old['nucleus']==nid and not doc['working'] and not doc['archived'],'Para importar uma revisão, use um POP publicado que ainda não tenha rascunho.',409)
   require(p.get('revision')==doc['revision'],'O POP foi alterado. Atualize a página.',409);number=old['number']+1
  else:number=1
  content=imported(c,pop,raw,name,nid,user) if raw is not None else blank(nid,user)
  if existing:
   for k in ('code','title','objective','owner','systems','keywords','readingRequired','requiredEmails'):content[k]=old['content'][k]
   content['readingAudience']=old['content'].get('readingAudience','selected' if old['content'].get('requiredEmails') else 'all')
   content['changeSummary']='Revisão importada do Word; confira as alterações.'
  vid=insertver(c,pop,number,content,user['email'])
  if existing:c.execute('UPDATE cj_pops_documents SET working_id=?,revision=revision+1 WHERE id=?',(vid,pop))
  else:c.execute('INSERT INTO cj_pops_documents VALUES (?,?,?,1,0)',(pop,None,vid))
  audit(c,pop,user['email'],'imported' if raw is not None else 'created',{'version':number,'name':name});bump(c)
 return {'ok':True,'id':pop,'version':vid}

def upload(connect,user,admin,p,raw,name):
 with connect() as c:
  lock(c);doc=getdoc(c,p.get('id'));require(doc['working'] and not doc['archived']);v=getver(c,doc['working']);require(v['status'] in ('draft','returned') and rights(nuclei(c)[v['nucleus']],user,admin)['edit']);require(p.get('revision')==doc['revision'],'O POP mudou. Atualize antes de anexar.',409)
  mime=image_mime(raw)
  if not mime:
   if name.lower().endswith('.pdf') and raw.startswith(b'%PDF-'):mime='application/pdf'
   elif name.lower().endswith('.docx'):
    parse(raw,name);mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
   else:raise Problem('Anexe PNG, JPEG, GIF, WebP, PDF ou DOCX.')
  if mime.startswith('image/') and len(raw)>5*1024*1024:raise Problem('Imagens devem ter até 5 MB.')
  identifier=putfile(c,doc['id'],raw,name,mime);audit(c,doc['id'],user['email'],'file_uploaded',{'file':identifier,'name':name})
 return {'id':identifier,'name':name,'mime':mime,'size':len(raw)}

def reading(connect,user,admin,p,progress=False):
 with connect() as c:
  lock(c);doc=getdoc(c,p.get('id'));v=getver(c,p.get('version'));require(v['pop']==doc['id'] and can_see(doc,v,user,admin,nuclei(c)));require(v['status'] in ('published','superseded') and not doc['archived'],'A ciência e o progresso só podem ser registrados em versões publicadas.',409);email=user['email'].lower()
  if progress:
   checked=p.get('checked');require(isinstance(checked,list) and len(checked)<=60 and all(isinstance(s,str) for s in checked),'Progresso inválido.',400);require(set(checked).issubset({s['id'] for s in v['content']['sections']}),'Etapa inválida.',400)
   old=c.execute('SELECT revision FROM cj_pops_progress WHERE version_id=? AND email=?',(v['id'],email)).fetchone();revision=old[0] if old else 0
   require(type(p.get('revision')) is int and p['revision']==revision,'Seu progresso foi alterado em outra aba. Reabra o POP para sincronizar.',409)
   c.execute('INSERT INTO cj_pops_progress VALUES (?,?,?,?,?) ON CONFLICT (version_id,email) DO UPDATE SET data=excluded.data,revision=excluded.revision,updated=excluded.updated',(v['id'],email,dumps(list(dict.fromkeys(checked))),revision+1,time.time()));return {'ok':True,'revision':revision+1}
  require(v['id']==doc['published'],'Uma nova versão já foi publicada. Consulte a versão atual antes de confirmar.',409);require(p.get('confirmed') is True,'Confirme que leu e compreendeu esta versão.',400)
  quiz=v['content']['quiz'];answers=p.get('answers',[])
  if v['content']['quizRequired']:
   require(isinstance(answers,list) and len(answers)==len(quiz) and all(type(a) is int for a in answers),'Responda todas as perguntas de compreensão.',400)
   wrong=[i+1 for i,q in enumerate(quiz) if answers[i]!=q['correct']]
   if wrong:raise Problem('Revise as respostas das perguntas '+', '.join(map(str,wrong))+'. A ciência ainda não foi registrada.',400)
  c.execute('INSERT INTO cj_pops_reads VALUES (?,?,?) ON CONFLICT (version_id,email) DO NOTHING',(v['id'],email,time.time()));audit(c,doc['id'],email,'read',{'version':v['number']})
 return {'ok':True}

def management(connect,user,admin):
 require(admin)
 with connect() as c:return {'revision':c.execute('SELECT revision FROM cj_pops_meta WHERE id=1').fetchone()[0],'nuclei':list(nuclei(c).values()),'users':[{'email':u['email'],'name':short(u['name'])} for u in directory(c)],'owner':user['email'].lower()==module_permissions.OWNER}

def save_nucleus(connect,user,admin,p):
 require(admin);name=text(p.get('name',''),100);require(bool(name),'Informe o nome do núcleo.',400)
 with connect() as c:
  lock(c);revision=c.execute('SELECT revision FROM cj_pops_meta WHERE id=1').fetchone()[0];require(type(p.get('revision')) is int and p['revision']==revision,'A configuração mudou. Reabra Gerenciar núcleos.',409);active={u['email'] for u in directory(c)};editors=p.get('editors',[]);reviewers=p.get('reviewers',[])
  require(isinstance(editors,list) and isinstance(reviewers,list) and all(isinstance(e,str) and e in active for e in editors+reviewers),'Selecione cadastros ativos da Central.',400)
  identifier=text(p.get('id',''),80) or uid();require(not p.get('id') or identifier in nuclei(c),'Núcleo não encontrado.',404)
  c.execute('INSERT INTO cj_pops_nuclei VALUES (?,?,?,?) ON CONFLICT (id) DO UPDATE SET name=excluded.name,editors=excluded.editors,reviewers=excluded.reviewers',(identifier,name,dumps(sorted(set(editors))),dumps(sorted(set(reviewers)))));audit(c,'',user['email'],'nucleus_saved',{'nucleus':identifier,'name':name,'editors':editors,'reviewers':reviewers});bump(c)
 return {'ok':True,'revision':revision+1,'id':identifier}

def report(connect,user,admin,pop,version=''):
 with connect() as c:
  doc=getdoc(c,pop);v=getver(c,version or doc['published'] or doc['working']);require(v['pop']==pop and any(rights(nuclei(c)[v['nucleus']],user,admin).values()));names=directory(c);receipts={e:t for e,t in c.execute('SELECT email,created FROM cj_pops_reads WHERE version_id=?',(v['id'],)).fetchall()};targets=v['content']['requiredEmails'];required=v['content']['readingRequired'];rows=[];progress={e:len(json.loads(raw)) for e,raw in c.execute('SELECT email,data FROM cj_pops_progress WHERE version_id=?',(v['id'],)).fetchall()}
  for u in names:
   if required and targets and u['email'] not in targets:continue
   rows.append({'email':u['email'],'name':short(u['name']),'readAt':receipts.get(u['email']),'checked':progress.get(u['email'],0),'total':len(v['content']['sections'])})
  active={u['email'] for u in names};historical=[{'email':e,'readAt':stamp} for e,stamp in receipts.items() if e not in active]
 return {'title':v['content']['title'],'number':v['number'],'version':v['id'],'required':required,'rows':rows,'historical':historical}


def visit(connect,user,admin,p):
 event=text(p.get('event',''),80)
 require(bool(re.fullmatch(r'[A-Za-z0-9_-]{16,80}',event)),'Identificador de abertura inválido.',400)
 with connect() as c:
  lock(c);doc=getdoc(c,p.get('id'));v=getver(c,p.get('version'))
  require(v['pop']==doc['id'] and can_see(doc,v,user,admin,nuclei(c)))
  email=user['email'].lower();existing=c.execute('SELECT pop_id,version_id FROM cj_pops_visits WHERE email=? AND event_id=?',(email,event)).fetchone()
  if existing:
   require(existing==(doc['id'],v['id']),'A abertura já foi registrada para outra consulta.',409)
   return {'ok':True,'recorded':False}
  c.execute('INSERT INTO cj_pops_visits VALUES (?,?,?,?,?,?,?,?)',(event,email,doc['id'],v['id'],short(user.get('name',email)),time.time(),nowdate(),0 if v['status'] in ('published','superseded') and not doc['archived'] else 1))
 return {'ok':True,'recorded':True}

def access_report(connect,user,admin,pop):
 require(admin,'Somente um admin com permissão de POPs e sessão administrativa pode consultar os acessos.')
 with connect() as c:
  doc=getdoc(c,pop);v=getver(c,doc['published'] or doc['working']);names={u['email']:short(u['name']) for u in directory(c)}
  rows=[{'email':email,'name':names.get(email,name),'count':count,'firstAt':first,'lastAt':last,'previews':previews} for email,name,count,first,last,previews in c.execute('SELECT email,MAX(name),COUNT(*),MIN(created),MAX(created),SUM(preview) FROM cj_pops_visits WHERE pop_id=? GROUP BY email ORDER BY COUNT(*) DESC,MAX(created) DESC',(pop,)).fetchall()]
  days=[{'day':day,'count':count} for day,count in c.execute('SELECT day,COUNT(*) FROM cj_pops_visits WHERE pop_id=? GROUP BY day ORDER BY day DESC LIMIT 30',(pop,)).fetchall()]
 return {'title':v['content']['title'],'total':sum(r['count'] for r in rows),'people':len(rows),'lastAt':max((r['lastAt'] for r in rows),default=None),'rows':rows,'days':days,'since':'Contagem iniciada após a instalação do registro de acessos.'}
