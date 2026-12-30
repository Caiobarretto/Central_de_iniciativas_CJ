"""Entrada aditiva: POPs → Lugares (se instalado) → NAC → núcleo original da Central."""
import gzip,os,re,importlib,importlib.util
from pathlib import Path
# Missing dependencies in an installed module must remain visible; do not swallow ImportError.
base_name=os.environ.get('POPS_BASE_MODULE','').strip() or ('seating_entry' if importlib.util.find_spec('seating_entry') else 'nac_entry')
if base_name in ('pops_entry','pops_addon','pops_store') or not re.fullmatch(r'[A-Za-z_]\w*',base_name):raise RuntimeError('POPS_BASE_MODULE inválido.')
base=importlib.import_module(base_name)
import server,fast_db,pops_store,pops_addon
pops_store.setup(server.connect)
import nac_contacts
nac_contacts.setup(server.connect)
ROOT=Path(__file__).parent/'pops'
def _dispatch(env,start_response):
 path=env.get('PATH_INFO','')
 if path.rstrip('/')=='/nac/agenda' or path.startswith('/api/nac/contacts/'):
  scope,token=fast_db.begin(server,env.get('REQUEST_METHOD','GET'))
  try:return nac_contacts.handle(env,start_response,server)
  finally:fast_db.end(scope,token)
 if path in ('/pops','/pops/') or path.startswith('/pops/') or path.startswith('/api/pops/'):
  scope,token=fast_db.begin(server,env.get('REQUEST_METHOD','GET'))
  try:return pops_addon.handle(env,start_response,server)
  finally:fast_db.end(scope,token)
 if path not in ('/central','/nac','/nac/'):return base.application(env,start_response)
 captured={}
 def capture(status,headers,exc_info=None):captured.update(status=status,headers=headers)
 response=base.application(env,capture)
 try:body=b''.join(response)
 finally:
  if hasattr(response,'close'):response.close()
 headers=captured['headers'];html=any(k.lower()=='content-type' and 'text/html' in v for k,v in headers)
 if captured['status'].startswith('200 ') and html:
  zipped=any(k.lower()=='content-encoding' and v=='gzip' for k,v in headers)
  if zipped:body=gzip.decompress(body)
  if path=='/central' and b'data-pops-nav' not in body:body=body.replace(b'</body>',('<script data-pops-nav="1">'+(ROOT/'central-nav.js').read_text(encoding='utf-8')+'</script></body>').encode(),1)
  if path in ('/nac','/nac/') and b'data-nac-contacts-nav' not in body:body=body.replace(b'</body>',('<script data-nac-contacts-nav>'+nac_contacts.navigation()+'</script></body>').encode(),1)
  if zipped:body=gzip.compress(body,compresslevel=3)
  headers=[(k,v) for k,v in headers if k.lower() not in ('content-length','etag','content-md5')]+[('Content-Length',str(len(body)))]
 start_response(captured['status'],headers);return [body]

# Camada visual comum; a cadeia de autorização e módulos acima permanece ativa.
import workspace_ui
workspace_ui.PAGES.setdefault('/nac/agenda',('nac','Agenda NAC','Contatos e experiências compartilhadas'))
def application(env,start_response):
 return workspace_ui.application(env,start_response,_dispatch,server)
