"""Camada adicional de lugares: preserva a aplicação e todos os arquivos da Central."""
import gzip
from pathlib import Path
import nac_entry
import server,fast_db,seating_addon
seating_addon.setup(server.connect)
ASSETS=Path(__file__).parent/'lugares'
ROUTES={'/lugares','/lugares/','/api/seating/state','/api/seating/plan','/api/seating/source','/api/seating/links'}

def application(env,start_response):
 path=env.get('PATH_INFO','')
 if path in ROUTES or path.startswith('/lugares/') or path.startswith('/api/seating/'):
  scope,token=fast_db.begin(server,env.get('REQUEST_METHOD','GET'))
  try:return seating_addon.handle(env,start_response,server)
  finally:fast_db.end(scope,token)
 if path!='/central':return nac_entry.application(env,start_response)
 captured={}
 def capture(status,headers,exc_info=None):captured.update(status=status,headers=headers)
 response=nac_entry.application(env,capture)
 try:body=b''.join(response)
 finally:
  if hasattr(response,'close'):response.close()
 headers=captured['headers'];html=any(k.lower()=='content-type' and 'text/html' in v for k,v in headers)
 if captured['status'].startswith('200 ') and html:
  compressed=any(k.lower()=='content-encoding' and v=='gzip' for k,v in headers)
  if compressed:body=gzip.decompress(body)
  if b'data-seating-nav' not in body:body=body.replace(b'</body>',('<script data-seating-nav="1">'+(ASSETS/'central-nav.js').read_text(encoding='utf-8')+'</script></body>').encode(),1)
  if compressed:body=gzip.compress(body,compresslevel=3)
  headers=[(k,v) for k,v in headers if k.lower() not in ('content-length','etag','content-md5')]+[('Content-Length',str(len(body)))]
 start_response(captured['status'],headers);return [body]
