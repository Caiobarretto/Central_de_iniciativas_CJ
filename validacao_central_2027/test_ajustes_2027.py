import base64,json,secrets,unittest
import test_revisao as core
import nac_campaign,nac_addon,nac_report,pops_store,nac_contacts
class NewExperienceTests(unittest.TestCase):
 def setUp(self):
  self.owner=core.Client().login(admin=True)
  with core.server.connect() as c:
   for table in ('nac_details','nac_agreements','nac_campaign_settings','nac_campaign_options'):c.execute('DELETE FROM '+table)
 def register(self,client='CLIENTE TESTE',when='2026-12-20',campaign=True):
  p={'action':'create','email':core.OWNER,'date':when,'client':client,'reference':secrets.token_hex(10),'requestKey':secrets.token_hex(16)}
  if campaign:p['campaign']=nac_campaign.config()['id']
  code,out=nac_addon.agreement(core.server.connect,self.owner.user,True,p);self.assertEqual(code,200);return out['id']
 def test_01_all_clients_and_dates_and_legacy_history(self):
  a=self.register('BANCO CLIENTE');b=self.register('OUTRO CLIENTE','2026-10-14')
  with core.server.connect() as c:c.execute('INSERT INTO nac_agreements VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',('legacy',core.OWNER,'Caio Teste','2026-11-06','LEGACY','GOL','',core.OWNER,1,1,1,'legacyrequestkey0000000000'))
  state=nac_campaign.state(core.server.connect,self.owner.user,True);self.assertEqual(state['total'],3);self.assertEqual({r['id'] for r in state['records']},{a,b,'legacy'});self.assertEqual(state['campaign']['client'],'Todos os clientes')
  dash=nac_report.dashboard(core.server.connect,'2026-12',campaign=nac_campaign.config()['id']);self.assertEqual(set(dash['clientOptions']),{'BANCO CLIENTE','OUTRO CLIENTE','GOL'})
 def test_02_registration_close_and_reopen_preserves_history(self):
  self.register();meta=nac_campaign.state(core.server.connect,self.owner.user,True)
  code,_=nac_campaign.set_registration(core.server.connect,self.owner.user,True,{'action':'registration','open':False,'revision':meta['revision']});self.assertEqual(code,200)
  self.assertFalse(nac_campaign.state(core.server.connect,self.owner.user,True)['canRegister']);self.assertEqual(nac_campaign.state(core.server.connect,self.owner.user,True)['total'],1)
  with core.server.connect() as c:rev=c.execute('SELECT revision FROM nac_meta').fetchone()[0]
  self.assertEqual(nac_campaign.set_registration(core.server.connect,self.owner.user,True,{'action':'registration','open':True,'revision':rev})[0],200)
 def test_03_goal_only_admin_and_not_monthly(self):
  with core.server.connect() as c:rev=c.execute('SELECT revision FROM nac_meta').fetchone()[0];before=c.execute('SELECT * FROM nac_goals').fetchall()
  p={'action':'goal','goal':720,'revision':rev};self.assertEqual(nac_campaign.set_registration(core.server.connect,self.owner.user,False,p)[0],403);self.assertEqual(nac_campaign.set_registration(core.server.connect,self.owner.user,True,p)[0],200);self.assertEqual(nac_campaign.metadata(core.server.connect)['goal'],720)
  with core.server.connect() as c:self.assertEqual(c.execute('SELECT * FROM nac_goals').fetchall(),before)
 def test_04_import_replaces_only_campaign_months(self):
  old=self.register('CLIENTE A','2026-01-05');keep=self.register('CLIENTE B','2026-02-05')
  with core.server.connect() as c:c.execute('INSERT INTO nac_agreements VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',('normal',core.OWNER,'Caio Teste','2026-01-10','NORMAL','CLIENTE X','',core.OWNER,1,1,1,'normalrequestkey000000000'))
  body={'filename':'mutirao.csv','file':base64.b64encode(b'Data;Identificador;Nome;Cliente\n2026-01-15;NOVO;NEGOCIADORA TESTE HISTORICO;CLIENTE C').decode(),'campaign':nac_campaign.config()['id'],'confirmCampaign':True}
  code,pre=nac_addon.import_agreements(core.server.connect,self.owner.user,True,body);self.assertEqual(code,200);self.assertFalse(pre['errors']);self.assertEqual(pre['currentCount'],1)
  code,out=nac_addon.import_agreements(core.server.connect,self.owner.user,True,{**body,'action':'commit','revision':pre['revision'],'replaceMonths':True});self.assertEqual(code,200)
  with core.server.connect() as c:ids={x[0] for x in c.execute('SELECT id FROM nac_agreements').fetchall()};self.assertIn(keep,ids);self.assertIn('normal',ids);self.assertNotIn(old,ids)
  self.assertEqual(nac_campaign.state(core.server.connect,self.owner.user,True)['total'],2)
 def test_05_generic_client_required_and_cannot_impersonate(self):
  with self.assertRaises(ValueError):self.register('')
  member=core.Client().login(core.MEMBER);p={'action':'create','email':core.OWNER,'date':'2026-12-20','client':'CLIENTE','campaign':nac_campaign.config()['id'],'requestKey':secrets.token_hex(16)}
  self.assertEqual(nac_addon.agreement(core.server.connect,member.user,False,p)[0],403)
 def prepared_pop(self):
  catalog=pops_store.catalog(core.server.connect,self.owner.user,True);nid=catalog['nuclei'][0]['id'];new=pops_store.create(core.server.connect,self.owner.user,True,{'nucleus':nid});doc=pops_store.detail(core.server.connect,self.owner.user,True,new['id']);content=doc['content'];content.update(title='POP TESTE OPCIONAL',code='TESTE-'+secrets.token_hex(4),objective='Teste de aprovação sem conclusão escrita.',reviewDue='2027-12-31',issues=[]);content['sections'][0]['blocks'][0]['text']='Uma etapa válida para conferência.';out=pops_store.mutate(core.server.connect,self.owner.user,True,{'id':doc['id'],'revision':doc['revision'],'action':'save','content':content});out=pops_store.mutate(core.server.connect,self.owner.user,True,{'id':doc['id'],'revision':out['revision'],'action':'submit'});return {'id':doc['id'],'revision':out['revision'],'action':'approve','note':'','contentChecked':True,'imagesChecked':True,'metadataChecked':True,'ownerException':True}
 def test_06_blank_conclusion_can_publish(self):
  p=self.prepared_pop();out=pops_store.mutate(core.server.connect,self.owner.user,True,p);doc=pops_store.detail(core.server.connect,self.owner.user,True,p['id']);self.assertEqual(doc['version']['status'],'published');self.assertEqual(doc['version']['comment'],'')
 def test_07_checks_and_owner_exception_still_required(self):
  p=self.prepared_pop()
  for key in ['contentChecked','ownerException']:
   with self.assertRaises(pops_store.Problem):pops_store.mutate(core.server.connect,self.owner.user,True,{**p,key:False})
 def test_08_old_and_new_links_share_generic_page(self):
  for url in ('/nac/gol','/nac/mutirao'):
   code,body,_=self.owner.call(url);self.assertEqual(code,200);self.assertIn(b'mutirao-hero',body);self.assertIn(b'wsRail',body)
  self.assertEqual(core.Client().call('/nac/mutirao')[0],302)
 def test_09_negative_contact_preview_contains_numbers(self):
  out=nac_contacts.add_contact(core.server.connect,self.owner.user,{'name':'CONTATO TESTE NEGATIVO','number':'81999990000','kind':'pending'})
  nac_contacts.event(core.server.connect,self.owner.user,{'pointId':out['pointId'],'event':secrets.token_hex(16),'outcome':'no_response','note':'Tentativa sem retorno.','day':'2026-12-30'})
  p=nac_contacts.catalog(core.server.connect,{'q':['CONTATO TESTE NEGATIVO']})['items'][0];self.assertEqual(p['negative'],1);self.assertEqual(p['phones'][0]['number'],'5581999990000');self.assertEqual(p['phones'][0]['outcome'],'no_response')
 def test_10_normal_monthly_refresh_preserves_campaign_membership(self):
  old=self.register('CLIENTE A','2026-01-05')
  with core.server.connect() as c:ref=c.execute('SELECT reference FROM nac_agreements WHERE id=?',(old,)).fetchone()[0]
  raw=f'Data;Identificador;Nome;Cliente\n2026-01-05;{ref};Caio Costa Barretto;CLIENTE A'.encode();body={'filename':'nac.csv','file':base64.b64encode(raw).decode()}
  _,pre=nac_addon.import_agreements(core.server.connect,self.owner.user,True,body);code,out=nac_addon.import_agreements(core.server.connect,self.owner.user,True,{**body,'action':'commit','replaceMonths':True,'revision':pre['revision']});self.assertEqual(code,200);self.assertEqual(nac_campaign.state(core.server.connect,self.owner.user,True)['total'],1)
 def test_11_campaign_import_links_existing_nac_case_without_duplication(self):
  with core.server.connect() as c:c.execute('INSERT INTO nac_agreements VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',('outside',core.OWNER,'Caio Teste','2026-01-10','LINK-1','CLIENTE A','',core.OWNER,1,1,1,'outside-request-key-000000'))
  raw=b'Data;Identificador;Nome;Cliente\n2026-01-10;LINK-1;Caio Costa Barretto;CLIENTE A';body={'filename':'mutirao.csv','file':base64.b64encode(raw).decode(),'campaign':nac_campaign.config()['id'],'confirmCampaign':True}
  _,pre=nac_addon.import_agreements(core.server.connect,self.owner.user,True,body);self.assertEqual(pre['linkedCount'],1);code,out=nac_addon.import_agreements(core.server.connect,self.owner.user,True,{**body,'action':'commit','replaceMonths':True,'revision':pre['revision']});self.assertEqual(code,200);self.assertEqual(out['linked'],1)
  with core.server.connect() as c:self.assertEqual(c.execute('SELECT COUNT(*) FROM nac_agreements WHERE active=1').fetchone()[0],1)
  self.assertEqual(nac_campaign.state(core.server.connect,self.owner.user,True)['total'],1)
