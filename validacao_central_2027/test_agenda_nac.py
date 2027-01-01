import base64,concurrent.futures,io,json,os,secrets,unittest
from unittest.mock import patch
import test_revisao as core
import nac_contacts as agenda,nac_contacts_import as parser,nac_addon
class AgendaTests(unittest.TestCase):
 def setUp(self):
  with core.server.connect() as c:
   for table in ['events','votes','sources','points','people','imports']:c.execute('DELETE FROM nac_contacts_'+table)
   c.execute('UPDATE nac_contacts_meta SET revision=1')
  self.admin=core.Client().login(admin=True)
 def post(self,path,data,client=None,csrf=True):
  client=client or self.admin;return client.call('/api/nac/contacts/'+path,'POST',data,{'HTTP_X_CSRF_TOKEN':client.csrf if csrf else ''})
 def seed(self,raw=None):
  raw=raw or 'ID;Cliente;Número;Último agente;Etiqueta;Resultado;Data\n1;ADV - ANA DE TESTE 5581999991111;5581999991111;AGENTE TESTE;CLIENTE SEM RESPOSTA;Fechamento por longa inatividade.;2026-01-01 10:00:00\n2;ANA DE TESTE 5581999991111;5581999991111;AGENTE TESTE;;Não especificado;2026-01-02 10:00:00\n3;AUTOR - OUTRA PESSOA 5581999992222;5581999992222;;;;2026-01-03 10:00:00\n4;5581999993333;5581999993333;;;;2026-01-04 10:00:00'.encode()
  p={'filename':'base.csv','file':base64.b64encode(raw).decode()};status,preview,_=self.post('import-preview',p);self.assertEqual(status,200);status,result,_=self.post('import-commit',{'id':preview['id'],'revision':preview['revision'],'confirm':True});self.assertEqual(status,200);return p,preview,result
 def first(self):
  with core.server.connect() as c:pid=c.execute("SELECT id FROM nac_contacts_people WHERE kind='lawyer_hint'").fetchone()[0]
  d=agenda.detail(core.server.connect,pid);return d,d['points'][0]
 def vote(self,point,outcome='responded',client=None,event=None,note='Contato conferido na negociação de teste.'):
  return self.post('event',{'pointId':point['id'],'event':event or secrets.token_hex(16),'outcome':outcome,'note':note,'day':'2026-01-10'},client)
 def test_01_admin_session_required_everywhere(self):
  guest=core.Client();member=core.Client().login(core.MEMBER);owner=core.Client().login()
  self.assertEqual(guest.call('/nac/agenda')[0],302)
  for client in [member,owner]:
   self.assertEqual(client.call('/nac/agenda')[0],403)
   for route in ['catalog','person?id=x','changes','event']:
    self.assertEqual(client.call('/api/nac/contacts/'+route)[0],403)
   self.assertFalse(client.call('/api/nac/contacts/access')[1]['allowed'])
  status,html,_=self.admin.call('/nac/agenda');self.assertEqual(status,200);self.assertIn(b'id="wsRail"',html)
 def test_02_csrf_and_origin_still_required(self):
  self.assertEqual(self.post('add',{'name':'TESTE','number':'81999991111'},csrf=False)[0],403)
  self.assertEqual(self.admin.call('/api/nac/contacts/add','POST',{'name':'TESTE','number':'81999991111'},{'HTTP_X_CSRF_TOKEN':self.admin.csrf,'HTTP_ORIGIN':'https://other.invalid'})[0],403)
 def test_03_import_groups_preserves_and_never_confirms(self):
  _,preview,result=self.seed();self.assertEqual(preview['summary']['rows'],4);self.assertEqual(preview['summary']['people'],3);self.assertEqual(preview['summary']['points'],3);d,p=self.first();self.assertEqual(p['outcome'],'unverified');self.assertEqual(p['sourceCount'],2);self.assertEqual(d['events'],[]);self.assertEqual(d['sourceTotal'],2)
 def test_04_repeat_import_preserves_manual_feedback(self):
  upload,preview,result=self.seed();d,p=self.first();self.assertEqual(self.vote(p)[0],200);again=self.post('import-preview',upload)[1];result=self.post('import-commit',{'id':again['id'],'revision':again['revision'],'confirm':True});self.assertEqual(result[0],200);self.assertEqual(result[1]['summary']['addedRows'],0);self.assertEqual(self.first()[1]['outcome'],'responded')
 def test_05_vote_idempotency_and_one_current_vote_per_actor(self):
  self.seed();d,p=self.first();key=secrets.token_hex(16);self.assertEqual(self.vote(p,event=key)[0],200);self.assertTrue(self.vote(p,event=key)[1]['repeated']);self.vote(p,'confirmed');result=agenda.detail(core.server.connect,d['person']['id']);self.assertEqual(len(result['events']),2);self.assertEqual(result['points'][0]['votes'],{'confirmed':1})
 def test_06_blocked_requires_explicit_reopen_reason(self):
  self.seed();d,p=self.first();self.assertEqual(self.vote(p,'blocked')[0],200);self.assertEqual(self.vote(p,'responded')[0],409);self.assertEqual(self.vote(p,'reopen',note='')[0],400);self.assertEqual(self.vote(p,'reopen')[0],200);self.assertEqual(self.vote(p)[0],200)
 def test_07_feedback_actor_cannot_be_forged(self):
  self.seed();d,p=self.first();payload={'pointId':p['id'],'event':secrets.token_hex(16),'outcome':'responded','note':'Teste','day':'2026-01-10','actor_email':'forged@example.invalid','actor_name':'Outra Pessoa'};self.assertEqual(self.post('event',payload)[0],200)
  with core.server.connect() as c:self.assertEqual(c.execute('SELECT actor_email FROM nac_contacts_events').fetchone()[0],core.OWNER)
 def test_08_import_conflict_private_preview_and_repeat_commit(self):
  upload,preview,result=self.seed();self.assertTrue(self.post('import-commit',{'id':preview['id'],'confirm':True})[1]['repeated']);next_preview=self.post('import-preview',upload)[1];d,p=self.first();self.vote(p);self.assertEqual(self.post('import-commit',{'id':next_preview['id'],'revision':next_preview['revision'],'confirm':True})[0],409)
 def test_09_manual_edit_version_and_reassignment_preserve_history(self):
  self.seed();d,p=self.first();self.vote(p);new=self.post('add',{'name':'OUTRA ADVOGADA TESTE','number':'81999994444','kind':'lawyer'})[1];out=self.post('reassign',{'pointId':p['id'],'version':p['version'],'targetId':new['personId']});self.assertEqual(out[0],200);moved=agenda.detail(core.server.connect,new['personId']);self.assertEqual(moved['sourceTotal'],2);self.assertEqual(len(moved['events']),1);who=moved['person'];payload={'id':who['id'],'version':who['version'],'name':'ADVOGADA TESTE','kind':'lawyer','oab':'PE / TESTE','note':'Conferido'};self.assertEqual(self.post('person-save',payload)[0],200);self.assertEqual(self.post('person-save',payload)[0],409)
 def test_10_syntax_is_not_proof_and_ids_are_not_phones(self):
  self.assertEqual(parser.phone('81999991111')['number'],'5581999991111');self.assertEqual(parser.phone('81999991111')['quality'],'compatible');self.assertEqual(parser.phone('123456789012345@lid')['quality'],'review');self.assertEqual(parser.phone('5581999991111000')['quality'],'review');self.assertEqual(parser.person('AUTOR - MARIA 5581999991111',parser.phone('81999991111'))['kind'],'party_hint');self.assertEqual(parser.person('5581999991111',parser.phone('81999991111'))['kind'],'unknown')
 def test_11_opt_in_rollout_is_not_enabled_by_default(self):
  self.seed();d,p=self.first();email=nac_addon.roster(core.server.connect)[0]['email'];client=core.Client().login(email)
  self.assertEqual(client.call('/api/nac/contacts/catalog')[0],403)
  with patch.dict(os.environ,{'AGENDA_NAC_ACCESS':'nac'}):
   self.assertEqual(client.call('/api/nac/contacts/catalog')[0],200);client.csrf=client.user['csrf'];self.assertEqual(self.vote(p,client=client)[0],200);self.assertEqual(self.post('add',{'name':'NÃO DEVE','number':'81999990000'},client)[0],403);self.assertEqual(core.Client().login(core.MEMBER).call('/api/nac/contacts/catalog')[0],403)
 def test_12_parallel_feedback_is_not_lost(self):
  self.seed();d,p=self.first();user=self.admin.user
  def one(i):return agenda.event(core.server.connect,user,{'pointId':p['id'],'event':secrets.token_hex(16),'outcome':'note','note':'Observação paralela '+str(i),'day':'2026-01-10'})
  with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:results=list(pool.map(one,range(12)))
  self.assertTrue(all(r['ok'] for r in results));self.assertEqual(len(agenda.detail(core.server.connect,d['person']['id'])['events']),12)
 def test_13_search_pagination_and_safe_markup(self):
  self.seed();rows=agenda.catalog(core.server.connect,{'q':['81999991111']});self.assertEqual(rows['total'],1);self.assertEqual(agenda.catalog(core.server.connect,{'kind':['unknown']})['total'],1);self.assertEqual(agenda.catalog(core.server.connect,{'q':["%' OR 1=1 --"]})['total'],0)
 def test_14_formulas_and_bad_file_rejected(self):
  with self.assertRaises(ValueError):parser.rows_from_file('x.xlsx',b'not a zip')
  self.assertEqual(self.post('import-preview',{'filename':'x.exe','file':base64.b64encode(b'x').decode()})[0],400)

 def test_15_import_reuses_manual_number_and_preserves_its_feedback(self):
  self.seed();d,p=self.first();who=d['person']['id'];out=self.post('add',{'personId':who,'number':'81999995555','kind':'lawyer'})[1];self.vote({'id':out['pointId']});raw=b'ID;Cliente;Numero\nNOVO;ADV - ANA DE TESTE;81999995555'
  self.seed(raw);detail=agenda.detail(core.server.connect,who);self.assertEqual(len(detail['points']),2);manual=next(x for x in detail['points'] if x['id']==out['pointId']);self.assertEqual(manual['sourceCount'],1);self.assertEqual(manual['outcome'],'responded')
