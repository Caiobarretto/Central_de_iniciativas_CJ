"""Navegação e apresentação comuns. Não concede nem altera permissões."""
import gzip,hashlib,hmac,html,importlib.util,json,logging,os,re
from functools import lru_cache
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PAGES={'/central':('central','Iniciativas','Ferramentas e atalhos para sua rotina'),'/nac':('nac','Painel NAC','Acordos, metas e resultados'),'/nac/gol':('mutirao','Painel de Mutirão','Todos os clientes, conquistas compartilhadas'),'/nac/mutirao':('mutirao','Painel de Mutirão','Todos os clientes, conquistas compartilhadas'),'/resultados-cj':('resultados','Resultados CJ','Indicadores e evolução da equipe'),'/pops':('pops','POPs e conhecimento','Procedimentos para consultar e aplicar'),'/lugares':('lugares','Lugares da sala','Sua posição em cada dia da semana'),'/pessoas':('pessoas','Pessoas e datas','Momentos e informações da equipe'),'/ferias':('ferias','Férias da equipe','Planeje os períodos da sua equipe')}
ASSETS={'/ui/activity.js':(ROOT/'cj/ui/activity.js','text/javascript; charset=utf-8'),'/ui/workspace.css':(ROOT/'cj/ui/workspace.css','text/css; charset=utf-8'),'/ui/workspace.js':(ROOT/'cj/ui/workspace.js','text/javascript; charset=utf-8'),'/ui/qca-logo.png':(ROOT/'Marca QCA .png','image/png')}
@lru_cache(maxsize=12)
def asset_bytes(path,mtime):return Path(path).read_bytes()
def read(path):return asset_bytes(str(path),path.stat().st_mtime_ns)
def version(path):return hashlib.sha256(read(path)).hexdigest()[:12]
def short(name):
 words=str(name or '').split('|')[0].strip().split();return ' '.join((words[0],words[-1]) if len(words)>1 else words).title() or 'Integrante'
def safe_json(value):return json.dumps(value,ensure_ascii=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
def response(start,code,data,mime='application/json; charset=utf-8',extra=None):
 raw=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False).encode()
 start(code,[('Content-Type',mime),('Content-Length',str(len(raw))),('Cache-Control','no-store'),('X-Content-Type-Options','nosniff')]+(extra or []));return [raw]
def shell(page,user,people):
 module,title,subtitle=page;name=short(user.get('name'));email=user['email'];initials=''.join(w[0] for w in name.split()[:2]);nav=[('central','Iniciativas','/central','grid','Ferramentas e automações'),('resultados','Resultados CJ','/resultados-cj','chart','Produtividade, RAI, IGP e IQN'),('nac','Painel NAC','/nac','handshake','Acordos e campanhas'),('pops','POPs e conhecimento','/pops','book','Procedimentos por núcleo'),('ferias','Férias da equipe','/ferias','calendar','Planejamento dos períodos'),('lugares','Lugares da sala','/lugares','seats','Escala semanal')]
 if people:nav.append(('pessoas','Pessoas e datas','/pessoas','people','Aniversários e informações'))
 nav.append(('perfil','Meu perfil','/central#perfil','user','Meus dados, férias e RAI'))
 commands=[{'id':'rai','title':'RAI · Meus indicadores','url':'/resultados-cj?module=rai','description':'Metas, GRD e evolução dos resultados'},{'id':'igp','title':'IGP','url':'/resultados-cj?module=igp','description':'Indicadores de gestão de pessoas'}]
 if people:commands.append({'id':'iqn','title':'IQN','url':'/resultados-cj?module=iqn','description':'Indicadores de qualidade do núcleo'})
 config={'commands':commands,'module':module,'title':title,'name':name,'email':email,'navigation':[{'id':k,'title':label,'url':url,'description':desc} for k,label,url,icon,desc in nav]}
 e=lambda s:html.escape(str(s),quote=True)
 photo=user.get('_workspace_photo','');avatar=('<img src="'+e(photo)+'" alt="" loading="eager">' if photo else '')+'<span>'+e(initials)+'</span>'
 links=''.join('<a class="ws-nav-link'+(' is-current' if k==('nac' if module in ('gol','mutirao') else module) else '')+'" href="'+e(url)+'" title="'+e(label)+'" aria-label="'+e(label)+'" data-ws-link="'+k+'"'+(' aria-current="page"' if k==('nac' if module in ('gol','mutirao') else module) else '')+'><span class="ws-icon" data-ws-icon="'+icon+'" aria-hidden="true"></span><span>'+e(label)+'</span></a>' for k,label,url,icon,desc in nav)
 return '''<a id="wsSkip" href="#workspace-main">Pular para o conteúdo</a><div id="wsShade" hidden></div><aside id="wsRail" aria-label="Navegação da Central"><a class="ws-brand" href="/central"><span class="ws-brand-mark">CJ<span></span></span><span><b>Central de Iniciativas</b><small>CONTROLADORIA JURÍDICA · QCA</small></span></a><div class="ws-rail-label">SEU ESPAÇO DE TRABALHO</div><nav id="wsNavigation" aria-label="Módulos">'''+links+'''</nav><div class="ws-rail-note"><span class="ws-rail-dot"></span><div><b>Informação que conecta.</b><span>Uma rotina mais simples, juntos.</span></div></div></aside><div id="wsTopbar"><button id="wsMenu" type="button" aria-label="Abrir navegação" aria-controls="wsRail" aria-expanded="false"><span data-ws-icon="menu" aria-hidden="true"></span></button><div class="ws-location"><small>CENTRAL CJ <span>/</span> <span id="wsBreadcrumb">'''+e(title)+'''</span></small><b id="wsPageTitle">'''+e(title)+'''</b></div><button type="button" id="wsQuickOpen"><span data-ws-icon="search" aria-hidden="true"></span><span>Ir para um módulo</span><kbd>Ctrl K</kbd></button><a id="wsUser" href="/central#perfil" title="Meu perfil"><span class="ws-avatar">'''+avatar+'''</span><span><b>'''+e(name)+'''</b><small>'''+e(email)+'''</small></span></a><button id="wsLogout" type="button" aria-label="Sair da Central" title="Sair da Central"><span data-ws-icon="logout" aria-hidden="true"></span><span>Sair</span></button></div><div id="wsNavigationProgress" role="status" aria-live="polite" hidden><i></i><span>Abrindo módulo…</span></div><div id="wsConnection" role="status" hidden>Você está sem conexão. As alterações precisam do servidor para ser salvas.</div><dialog id="wsQuickDialog" aria-labelledby="wsQuickTitle"><div class="ws-quick-head"><div><small>NAVEGAÇÃO RÁPIDA</small><h2 id="wsQuickTitle">Aonde vamos?</h2></div><button id="wsQuickClose" type="button" aria-label="Fechar busca">×</button></div><label class="ws-quick-search"><span data-ws-icon="search" aria-hidden="true"></span><input id="wsQuickSearch" type="search" autocomplete="off" placeholder="Busque um módulo: RAI, férias, POPs…" aria-label="Buscar módulo"></label><div id="wsQuickResults"></div><p class="ws-quick-tip">Use ↑ ↓ para navegar, Enter para abrir e Esc para fechar.</p></dialog><script type="application/json" id="wsConfig">'''+safe_json(config)+'</script>'
def presentation_notice(raw):
 text=raw.decode('utf-8')
 message='<section id="wsInstallNotice" role="status" style="margin:16px;padding:16px;border:1px solid #dccbe9;border-radius:12px;background:#faf6ff;color:#503268;font:14px Segoe UI,Arial,sans-serif"><b>A atualização visual ainda está incompleta.</b> Os módulos continuam disponíveis com o visual anterior. <a href="/central">Voltar à Central</a></section>'
 return re.sub(r'<body\b[^>]*>',lambda m:m[0]+message,text,count=1,flags=re.I).encode()
def vacation_page():
 file=ROOT/'cj/ferias.html'
 try:return read(file)
 except OSError:
  logging.warning('Página independente de férias ausente; reutilizando a fonte do calendário existente.')
  original=read(ROOT/'index.html').decode('utf-8')
  match=re.search(r'<script[^>]*id="vacationsSource"[^>]*>(.*?)</script>',original,re.S)
  if not match:raise FileNotFoundError('Fonte do calendário indisponível.')
  import central_experience
  return central_experience.vacation_loading(json.loads(match[1])).encode()
def decorate(raw,page,user,people):
 text=raw.decode('utf-8')
 if 'id="wsRail"' in text:return raw
 # Presentation assets are optional to core module availability. Read before changing markup.
 css=ROOT/'cj/ui/workspace.css';js=ROOT/'cj/ui/workspace.js'
 try:css_version=version(css);js_version=version(js)
 except OSError:
  logging.warning('Instalação visual incompleta: envie cj/ui/workspace.css e cj/ui/workspace.js nas pastas corretas.')
  return presentation_notice(raw)
 try:network=read(ROOT/'cj/ui/network.js').decode()
 except OSError:
  logging.warning('cj/ui/network.js ausente; mantendo a navegação sem a otimização opcional de consultas.')
  network=''
 head=''
 if network:head+='<script data-cj-network>'+network+'</script>'
 try:head+='<script data-cj-activity>'+read(ROOT/'cj/ui/activity.js').decode()+'</script><script data-cj-loading>'+read(ROOT/'cj/loading.js').decode()+'</script>'
 except OSError:logging.warning('Carregamento global indisponível; envie cj/ui/activity.js e cj/loading.js.')
 if head:text=re.sub(r'<head\b[^>]*>',lambda m:m[0]+head,text,count=1,flags=re.I)
 module=page[0];text=re.sub(r'<html\b',lambda m:m[0]+' data-cj-shell="true" data-cj-module="'+module+'"',text,count=1,flags=re.I)
 def main(m):
  tag=m[0]
  if not re.search(r'\bid\s*=',tag):tag=tag[:-1]+' id="workspace-main" tabindex="-1">'
  return tag
 text=re.sub(r'<main\b[^>]*>',main,text,count=1,flags=re.I)
 text=re.sub(r'<body\b[^>]*>',lambda m:m[0]+shell(page,user,people),text,count=1,flags=re.I)
 text=text.replace('</head>','<meta name="theme-color" content="#202847"><link rel="icon" href="/favicon.png"><link rel="stylesheet" href="/ui/workspace.css?v='+css_version+'"><script defer src="/ui/workspace.js?v='+js_version+'"></script></head>',1)
 if module!='central':text=re.sub(r'<footer\b',lambda m:m[0]+' data-ws-original-footer hidden',text,flags=re.I)
 if module!='central':text=text.replace('</body>','<footer id="wsFooter"><img src="/ui/qca-logo.png" alt="Queiroz Cavalcanti Advocacia"><span>© <span data-ws-year></span> Queiroz Cavalcanti Advocacia</span></footer></body>',1)
 return text.encode()
def application(env,start,base,server):
 path=env.get('PATH_INFO','');canonical=path.rstrip('/') or '/';method=env.get('REQUEST_METHOD','GET')
 if path.startswith('/api/glpi/') and importlib.util.find_spec('glpi_queue') is None:
  worker=path.startswith('/api/glpi/worker/')
  if worker:
   token=os.environ.get('RPA_WORKER_TOKEN','')
   if len(token)<32 or not hmac.compare_digest(env.get('HTTP_AUTHORIZATION',''),'Bearer '+token):return response(start,'403 Forbidden',{'error':'Executor não autorizado.'})
  elif not server.sso_auth.current(env,server.connect):return response(start,'401 Unauthorized',{'error':'Entre na Central para continuar.'})
  return response(start,'503 Service Unavailable',{'error':'A instalação GLPI está incompleta: faltam os arquivos originais da fila e do executor. Solicite a instalação ao administrador antes de executar.','code':'GLPI_NOT_INSTALLED'})
 if path in ASSETS:
  if method not in ('GET','HEAD'):return response(start,'405 Method Not Allowed',{'error':'Método não permitido.'},extra=[('Allow','GET, HEAD')])
  file,mime=ASSETS[path]
  try:raw=read(file)
  except OSError:return response(start,'404 Not Found',{'error':'Arquivo visual não encontrado. Confira a pasta cj/ui no repositório.'})
  tag='"'+hashlib.sha256(raw).hexdigest()+'"';headers=[('Content-Type',mime),('Cache-Control','public, max-age=3600'),('ETag',tag),('X-Content-Type-Options','nosniff')]
  if env.get('HTTP_IF_NONE_MATCH')==tag:start('304 Not Modified',headers);return []
  start('200 OK',headers+[('Content-Length',str(len(raw)))]);return [] if method=='HEAD' else [raw]
 if canonical not in PAGES:
  # Login/credentials share feedback and loading, without adding the module rail.
  if canonical not in ('/','/index.html','/carregando','/login.html','/credenciais.html') or method!='GET':return base(env,start)
  captured={}
  def capture_plain(status,headers,exc_info=None):captured.update(status=status,headers=headers)
  result=base(env,capture_plain)
  try:raw=b''.join(result)
  finally:
   if hasattr(result,'close'):result.close()
  headers=captured['headers'];is_html=any(k.lower()=='content-type' and 'text/html' in v for k,v in headers)
  if captured['status'].startswith('200 ') and is_html:
   zipped=any(k.lower()=='content-encoding' and v=='gzip' for k,v in headers)
   if zipped:raw=gzip.decompress(raw)
   try:
    activity=read(ROOT/'cj/ui/activity.js').decode();tag=version(ROOT/'cj/ui/workspace.css')
    text=raw.decode();text=re.sub(r'<head\b[^>]*>',lambda m:m[0]+'<link rel="stylesheet" href="/ui/workspace.css?v='+tag+'"><script data-cj-activity>'+activity+'</script>',text,count=1,flags=re.I);raw=text.encode()
   except OSError:logging.warning('Carregamento compartilhado de login indisponível.')
   if zipped:raw=gzip.compress(raw,compresslevel=3)
   headers=[(k,v.replace("style-src 'unsafe-inline'","style-src 'self' 'unsafe-inline'")) if k.lower()=='content-security-policy' else (k,v) for k,v in headers]
  headers=[(k,v) for k,v in headers if k.lower() not in ('content-length','etag')]+[('Content-Length',str(len(raw)))]
  start(captured['status'],headers);return [raw]
 captured={}
 def capture(status,headers,exc_info=None):captured.update(status=status,headers=headers)
 if canonical=='/ferias':
  identity=server.sso_auth.current(env,server.connect)
  if not identity:return response(start,'302 Found',b'',extra=[('Location','/')])
  if method!='GET':return response(start,'405 Method Not Allowed',{'error':'Método não permitido.'})
  try:body=vacation_page()
  except (OSError,ValueError,TypeError):return response(start,'503 Service Unavailable',b'<html lang="pt-BR"><meta charset="utf-8"><title>Calendario indisponivel</title><body><h1>Calendario temporariamente indisponivel</h1><p>Envie cj/ferias.html para concluir a atualizacao.</p><a href="/central">Voltar a Central</a></body></html>',mime='text/html; charset=utf-8')
  captured={'status':'200 OK','headers':[('Content-Type','text/html; charset=utf-8'),('Cache-Control','no-store')]}
 else:
  result=base(env,capture)
  try:body=b''.join(result)
  finally:
   if hasattr(result,'close'):result.close()
 headers=captured['headers'];status=captured['status'];is_html=any(k.lower()=='content-type' and 'text/html' in v for k,v in headers)
 if method=='GET' and status.startswith('200 ') and is_html:
  compressed=any(k.lower()=='content-encoding' and v.lower()=='gzip' for k,v in headers)
  if compressed:body=gzip.decompress(body)
  import module_permissions,fast_db
  scope,token=fast_db.begin(server,method)
  try:
   identity=server.sso_auth.current(env,server.connect)
   if identity:
    import nac_people
    with server.connect() as db:photo=nac_people.photos(db,[identity['email']]).get(identity['email'],'')
    identity={**identity,'_workspace_photo':photo}
    body=decorate(body,PAGES[canonical],identity,module_permissions.can_view(identity,server.connect,'pessoas'))
  finally:fast_db.end(scope,token)
  headers=[(k,v) for k,v in headers if k.lower() not in ('content-length','content-encoding','etag','content-md5')]
  # Permit only this origin's two presentation assets in existing inline-only policies.
  headers=[(k,v.replace("script-src 'unsafe-inline'","script-src 'self' 'unsafe-inline'").replace("style-src 'unsafe-inline'","style-src 'self' 'unsafe-inline'")) if k.lower()=='content-security-policy' else (k,v) for k,v in headers]
  from nac_entry import accepts_gzip
  if accepts_gzip(env.get('HTTP_ACCEPT_ENCODING','')):body=gzip.compress(body,compresslevel=3);headers.append(('Content-Encoding','gzip'))
  vary=next((v for k,v in headers if k.lower()=='vary'),'');headers=[(k,v) for k,v in headers if k.lower()!='vary'];headers.append(('Vary',', '.join(dict.fromkeys([x.strip() for x in vary.split(',') if x.strip()]+['Accept-Encoding']))))
 headers=[(k,v) for k,v in headers if k.lower()!='content-length']+[('Content-Length',str(len(body)))]
 start(status,headers);return [body]
