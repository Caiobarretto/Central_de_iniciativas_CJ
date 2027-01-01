"""Regressão local isolada. Nunca usa DATABASE_URL nem altera o banco da equipe."""
import atexit,base64,concurrent.futures,gzip,hashlib,io,json,os,secrets,sys,tempfile,unittest
from http.cookies import SimpleCookie
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
TEST_DATA=tempfile.TemporaryDirectory(prefix='cj-review-');atexit.register(TEST_DATA.cleanup)
PASSWORD=secrets.token_urlsafe(24);ORIGIN='https://central-teste.invalid'
os.environ.update(DATA_DIR=TEST_DATA.name,ADMIN_PASSWORD=PASSWORD,PUBLIC_URL=ORIGIN,ACCESS_MODE='profile',COOKIE_SECURE='true',REQUIRE_POSTGRES='false')
for key in ('DATABASE_URL','RENDER','RPA_WORKER_TOKEN','RPA_QUEUE_KEY'):os.environ.pop(key,None)
import pops_entry,server,users_directory,admin_access,module_permissions,nac_addon,nac_report,rai_results,pops_store,vacation_approvals
OWNER=admin_access.OWNER
LEADER='revisao.lider@queirozcavalcanti.adv.br';MEMBER='revisao.integrante@queirozcavalcanti.adv.br';OTHER='revisao.outro@queirozcavalcanti.adv.br';DELEGATE='revisao.admin@queirozcavalcanti.adv.br'
for email,name,leader in [(LEADER,'LIDER REVISAO',''),(MEMBER,'INTEGRANTE REVISAO','LIDER REVISAO'),(OTHER,'OUTRO TESTE',''),(DELEGATE,'ADMIN REVISAO','')]:
 data=users_directory.read(server.connect);status,_=users_directory.mutate(server.connect,{'action':'save','version':data['version'],'user':{'name':name,'email':email,'leader':leader,'active':True}});assert status==200
class Client:
 def __init__(self):self.cookies={};self.user=None;self.csrf=''
 def call(self,path,method='GET',data=None,headers=None):
  raw=json.dumps(data or {}).encode();captured={};env={'PATH_INFO':path.partition('?')[0],'QUERY_STRING':path.partition('?')[2],'REQUEST_METHOD':method,'wsgi.input':io.BytesIO(raw),'CONTENT_LENGTH':str(len(raw)),'CONTENT_TYPE':'application/json','HTTP_COOKIE':'; '.join(k+'='+v for k,v in self.cookies.items()),'HTTP_ORIGIN':ORIGIN,'HTTP_HOST':'central-teste.invalid','wsgi.url_scheme':'https','REMOTE_ADDR':'127.0.0.1'};env.update(headers or {})
  response=pops_entry.application(env,lambda status,values:captured.update(status=int(status[:3]),headers=values));body=b''.join(response)
  for key,value in captured['headers']:
   if key.lower()=='set-cookie':
    for k,c in SimpleCookie(value).items():
     if c.value:self.cookies[k]=c.value
     else:self.cookies.pop(k,None)
  if any(k.lower()=='content-encoding' and v=='gzip' for k,v in captured['headers']):body=gzip.decompress(body)
  try:parsed=json.loads(body)
  except (ValueError,UnicodeError):parsed=body
  return captured['status'],parsed,captured['headers']
 def login(self,email=OWNER,admin=False):
  assert self.call('/auth/profile/select','POST',{'email':email})[0]==200
  self.user=self.call('/api/me')[1]['user']
  if admin:
   status,data,_=self.call('/api/login','POST',{'username':os.environ.get('ADMIN_USER','admin'),'password':PASSWORD});assert status==200;self.csrf=data['csrf']
  return self
class ReviewTests(unittest.TestCase):
 def test_01_unauthenticated_routes(self):
  c=Client()
  for path in ('/central','/pops','/nac','/resultados-cj','/lugares','/ferias'):
   with self.subTest(path=path):self.assertEqual(c.call(path)[0],302)
  for path in ('/api/pops/catalog','/api/seating/state','/api/vacations','/api/cj/rai'):
   with self.subTest(path=path):self.assertEqual(c.call(path)[0],401)
 def test_02_navigation_and_admin_password_preserved(self):
  c=Client().login();self.assertFalse(c.call('/api/session')[1]['authenticated']);self.assertEqual(c.call('/api/admin/access')[0],401)
  c.login(admin=True);self.assertTrue(c.call('/api/session')[1]['authenticated']);self.assertEqual(c.call('/api/admin/access')[0],200)
  for path in ('/central','/pops','/nac','/nac/gol','/resultados-cj','/lugares','/pessoas','/ferias'):
   with self.subTest(path=path):
    status,body,headers=c.call(path,headers={'HTTP_ACCEPT_ENCODING':'gzip'});self.assertEqual(status,200);self.assertEqual(body.count(b'id="wsRail"'),1);self.assertIn(b'/ui/workspace.css?v=',body);self.assertEqual(body.count(b'id="wsFooter"'),0 if path=='/central' else 1)
 def test_03_ordinary_member_cannot_administer(self):
  c=Client().login(MEMBER)
  for path in ('/api/admin/access','/api/admin/users','/api/pops/admin','/api/pops/accesses?id=coordenacao-procuracoes-subs','/api/seating/links'):
   with self.subTest(path=path):self.assertEqual(c.call(path)[0],403)
  for path in ('/api/cj/results','/api/cj/rai','/api/cj/igp','/api/nac/state'):
   status,data,_=c.call(path);self.assertEqual(status,200);self.assertFalse(data.get('canAdmin',False))
  self.assertEqual(c.call('/pessoas')[0],403);self.assertEqual(c.call('/api/cj/iqn')[0],403)
  body=c.call('/central')[1];self.assertNotIn(b'data-ws-link="pessoas"',body)
 def test_04_leadership_read_scope(self):
  member=Client().login(MEMBER);leader=Client().login(LEADER)
  self.assertEqual(leader.call('/pessoas')[0],200);self.assertEqual(leader.call('/api/cj/iqn')[0],200)
  data={'rows':[{'responsavel':'LIDER REVISAO'},{'responsavel':'INTEGRANTE REVISAO'},{'responsavel':'OUTRO TESTE'}],'leaders':{}}
  rows,scope=rai_results.visible_rows(server.connect,leader.user,data);self.assertEqual(scope,'leadership');self.assertEqual({r['responsavel'] for r in rows},{'LIDER REVISAO','INTEGRANTE REVISAO'})
  rows,scope=rai_results.visible_rows(server.connect,member.user,data);self.assertEqual(scope,'individual');self.assertEqual([r['responsavel'] for r in rows],['INTEGRANTE REVISAO'])
  vacations=leader.call('/api/vacations')[1];self.assertTrue(all(e.get('email') in {LEADER,MEMBER} for e in vacations['employees']))
 def test_05_delegated_admin_is_still_scoped_and_bound(self):
  owner=Client().login(admin=True);access=owner.call('/api/admin/access')[1]
  status,_,_=owner.call('/api/admin/access','POST',{'action':'add','email':DELEGATE,'permissions':['central'],'version':access['version']},{'HTTP_X_CSRF_TOKEN':owner.csrf});self.assertEqual(status,200)
  c=Client().login(DELEGATE,True);self.assertEqual(c.call('/api/admin/permissions/me')[1]['permissions'],['central']);self.assertEqual(c.call('/api/admin/access')[0],403);self.assertEqual(c.call('/api/pops/admin')[0],403);self.assertFalse(c.call('/api/cj/rai')[1]['canAdmin'])
  regular=Client().login(MEMBER);regular.cookies['cj_session']=owner.cookies['cj_session'];self.assertFalse(regular.call('/api/session')[1]['authenticated'])
 def test_06_csrf_is_still_required(self):
  c=Client().login(admin=True);d=c.call('/api/data')[1]
  self.assertEqual(c.call('/api/data','POST',d)[0],403)
  self.assertEqual(c.call('/api/data','POST',d,{'HTTP_X_CSRF_TOKEN':c.csrf,'HTTP_ORIGIN':'https://other.invalid'})[0],403)
  c.call('/api/pops/catalog');self.assertEqual(c.call('/api/pops/visit','POST',{'id':'coordenacao-procuracoes-subs','event':'review-event-0000000001'})[0],403)
 def test_07_pop_access_is_not_read_receipt(self):
  c=Client().login(admin=True);catalog=c.call('/api/pops/catalog')[1];doc=c.call('/api/pops/document?id=coordenacao-procuracoes-subs')[1];before=pops_store.access_report(server.connect,c.user,True,doc['id'])['total'];payload={'id':doc['id'],'version':doc['version']['id'],'event':'review-event-'+secrets.token_hex(16)}
  self.assertTrue(c.call('/api/pops/visit','POST',payload,{'HTTP_X_CSRF_TOKEN':catalog['csrf']})[1]['recorded']);self.assertFalse(c.call('/api/pops/visit','POST',payload,{'HTTP_X_CSRF_TOKEN':catalog['csrf']})[1]['recorded']);report=c.call('/api/pops/accesses?id='+doc['id'])[1];self.assertEqual(report['total'],before+1);self.assertIsNone(c.call('/api/pops/document?id='+doc['id'])[1]['readAt'])
 def test_08_nac_replaces_only_imported_month(self):
  c=Client().login(admin=True)
  with server.connect() as db:db.execute('DELETE FROM nac_details');db.execute('DELETE FROM nac_agreements')
  def send(month,refs):
   raw=('Data;Identificador;Nome;Cliente\n'+'\n'.join(f'{month}-05;{ref};NEGOCIADORA HISTORICA TESTE;CLIENTE TESTE' for ref in refs)).encode();body={'filename':'revisao.csv','file':base64.b64encode(raw).decode()};status,preview=nac_addon.import_agreements(server.connect,c.user,True,body);self.assertEqual(status,200);self.assertFalse(preview['errors']);status,out=nac_addon.import_agreements(server.connect,c.user,True,{**body,'action':'commit','replaceMonths':True,'revision':preview['revision']});self.assertEqual(status,200);return preview
  send('2026-01',['JAN1','JAN2']);send('2026-12',['DEZ1','DEZ2']);preview=send('2026-12',['DEZ3']);self.assertEqual(preview['preservedCount'],2)
  with server.connect() as db:rows=db.execute('SELECT closed,reference,name FROM nac_agreements WHERE active=1').fetchall()
  self.assertEqual({r[1] for r in rows},{'JAN1','JAN2','DEZ3'});self.assertTrue(all(r[2] for r in rows));self.assertEqual(nac_addon.import_agreements(server.connect,c.user,False,{})[0],403)
 def test_09_nac_invalid_file_preserves_data_and_revision(self):
  c=Client().login(admin=True)
  with server.connect() as db:before=db.execute('SELECT COUNT(*) FROM nac_agreements').fetchone()[0];rev=db.execute('SELECT revision FROM nac_meta').fetchone()[0]
  body={'filename':'erro.csv','file':base64.b64encode(b'Data;Identificador;Nome\ndata-invalida;X;NOME HISTORICO').decode()};_,preview=nac_addon.import_agreements(server.connect,c.user,True,body);self.assertTrue(preview['errors']);status,_=nac_addon.import_agreements(server.connect,c.user,True,{**body,'action':'commit','replaceMonths':True,'revision':preview['revision']});self.assertEqual(status,400)
  with server.connect() as db:self.assertEqual(db.execute('SELECT COUNT(*) FROM nac_agreements').fetchone()[0],before);self.assertEqual(db.execute('SELECT revision FROM nac_meta').fetchone()[0],rev)
 def test_10_assets_cache_and_traversal(self):
  c=Client();status,body,headers=c.call('/ui/workspace.js');self.assertEqual(status,200);tag=dict(headers)['ETag'];self.assertEqual(c.call('/ui/workspace.js',headers={'HTTP_IF_NONE_MATCH':tag})[0],304);self.assertEqual(c.call('/ui/workspace.js','POST')[0],405);self.assertNotEqual(c.call('/ui/../users_seed.json')[0],200)
 def test_11_missing_external_robots_are_explicit(self):
  c=Client().login();status,data,_=c.call('/api/glpi/health');self.assertEqual(status,503);self.assertEqual(data['code'],'GLPI_NOT_INSTALLED');self.assertEqual(c.call('/api/rpa/health')[0],503)
 def test_12_logout_revokes_profile_and_admin(self):
  c=Client().login(admin=True);self.assertEqual(c.call('/auth/logout','POST',headers={'HTTP_X_CSRF_TOKEN':c.user['csrf']})[0],200);self.assertIsNone(c.call('/api/me')[1]['user']);self.assertEqual(c.call('/ferias')[0],302)
 def test_13_concurrent_readers(self):
  c=Client().login(MEMBER);cookies=c.cookies.copy()
  def one(_):
   client=Client();client.cookies=cookies.copy();return client.call('/api/seating/state')[0]
  with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:self.assertEqual(list(executor.map(one,range(30))),[200]*30)
 def test_14_excel_engine_small_workbook(self):
  import re,zipfile
  import xml.etree.ElementTree as ET
  source=(ROOT/'ferramentas/Tratamento_Segmentos_CJ.html').read_text();match=re.search(r'<script[^>]*id="pythonSource"[^>]*>(.*?)</script>',source,re.S);engine={};exec(compile(json.loads(match[1]),'segments-engine','exec'),engine)
  self.assertEqual(engine['classify']('Auto','Movida'),'Auto');self.assertEqual(engine['classify']('Outro','Mapfre Vida'),'Vida')
  ns=engine['NS'];tag=lambda name:'{'+ns+'}'+name
  def worksheet(rows):
   root=ET.Element(tag('worksheet'));data=ET.SubElement(root,tag('sheetData'))
   for i,values in enumerate(rows,1):
    row=ET.SubElement(data,tag('row'),{'r':str(i)})
    for col,value in zip('ABC',values):ET.SubElement(ET.SubElement(ET.SubElement(row,tag('c'),{'r':col+str(i),'t':'inlineStr'}),tag('is')),tag('t')).text=value
   return ET.tostring(root,encoding='utf-8',xml_declaration=True)
  values=[['Segmento','Célula','ID'],['bancário','BANCO','1'],['automotivo','AUTO','2'],['Comércio varejista','COMERCIO','3'],['Outro','Mapfre Vida','4'],['Auto','Movida','5'],['Outro','Saúde S/A','6']]
  other=worksheet([['Preservar','Tudo','Aqui']]);folder=Path(TEST_DATA.name);original=folder/'input.xlsx';result=folder/'output.xlsx'
  with zipfile.ZipFile(original,'w') as z:
   z.writestr('xl/workbook.xml','<workbook xmlns="'+ns+'" xmlns:r="'+engine['REL']+'"><sheets><sheet name="Base" sheetId="1" r:id="rId1"/><sheet name="Outra" sheetId="2" r:id="rId2"/></sheets></workbook>')
   z.writestr('xl/_rels/workbook.xml.rels','<Relationships xmlns="'+engine['PKG']+'"><Relationship Id="rId1" Type="'+engine['REL']+'/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="'+engine['REL']+'/worksheet" Target="worksheets/sheet2.xml"/></Relationships>')
   z.writestr('[Content_Types].xml','<Types xmlns="'+engine['CT']+'"/>');z.writestr('xl/worksheets/sheet1.xml',worksheet(values));z.writestr('xl/worksheets/sheet2.xml',other)
  report=engine['process'](original,result);self.assertEqual(report['rows'],6);self.assertEqual(report['total'],6);self.assertEqual(report['summary'],{'Bancário':1,'Auto':2,'Varejo':1,'Vida':1,'Saúde':1})
  with zipfile.ZipFile(result) as z:self.assertEqual(z.read('xl/worksheets/sheet2.xml'),other);self.assertTrue(any('cj_summary_' in name for name in z.namelist()))
 def test_15_vacation_proposal_and_only_current_leader_approval(self):
  admin=Client().login(admin=True);leader=Client().login(LEADER);member=Client().login(MEMBER);current=admin.call('/api/vacations')[1];year=current['planningYear'];employee={'id':'revisao_employee','name':'INTEGRANTE REVISAO','email':MEMBER,'nucleus':'TESTE','subnucleus':'TESTE','periods':[{'id':'revisao_period','start':str(year)+'-02-01','end':str(year)+'-02-10','declaredDays':10}]}
  proposal={**current,'employees':[e for e in current['employees'] if e.get('email')!=MEMBER]+[employee]};status,out,_=admin.call('/api/vacations','POST',proposal,{'HTTP_X_CSRF_TOKEN':admin.csrf});self.assertEqual(status,200);self.assertEqual(out['pendingCount'],1)
  requests=leader.call('/api/vacations/requests')[1]['requests'];request=next(r for r in requests if r['email']==MEMBER and r['status']=='pending');self.assertTrue(request['canReview']);payload={'action':'approve','id':request['id'],'version':request['version']}
  self.assertEqual(member.call('/api/vacations/requests','POST',payload,{'HTTP_X_CSRF_TOKEN':member.user['csrf']})[0],403);self.assertEqual(leader.call('/api/vacations/requests','POST',payload,{'HTTP_X_CSRF_TOKEN':leader.user['csrf']})[0],200)
  saved=member.call('/api/vacations')[1]['employees'];self.assertTrue(any(e['id']=='revisao_employee' and e['periods']==employee['periods'] for e in saved));self.assertEqual(leader.call('/api/vacations/requests','POST',payload,{'HTTP_X_CSRF_TOKEN':leader.user['csrf']})[0],409)
 def test_16_no_static_team_vacation_seed_in_pages(self):
  import re
  c=Client().login(MEMBER)
  standalone=c.call('/ferias')[1].decode();embedded=c.call('/central')[1].decode();source=json.loads(re.search(r'<script[^>]*id="vacationsSource"[^>]*>(.*?)</script>',embedded,re.S)[1])
  for page in [standalone,source]:
   seed=json.loads(re.search(r'<script[^>]*id="vacationSeed"[^>]*>(.*?)</script>',page,re.S)[1]);self.assertEqual(seed['employees'],[])
if __name__=='__main__':unittest.main(verbosity=2)
