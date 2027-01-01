"""Importa relatório de realizados e produz agregações apenas dos participantes do Painel NAC."""
import json,secrets,time,re
from decimal import Decimal,InvalidOperation,ROUND_HALF_UP
from datetime import datetime,date
from collections import Counter
from nac_addon import norm,roster,today,lock,display,historical_key,reporting_roster
EXTERNAL=[{'email':'external:arruda','name':'Arruda','external':True},{'email':'external:igor','name':'Igor Pereira','external':True}]

def setup(c):
    c.execute('CREATE TABLE IF NOT EXISTS nac_details (agreement_id TEXT PRIMARY KEY,data TEXT NOT NULL)')
    c.execute('CREATE TABLE IF NOT EXISTS nac_import_backups (id TEXT PRIMARY KEY,created DOUBLE PRECISION NOT NULL,actor TEXT NOT NULL,data TEXT NOT NULL)')
    c.execute('CREATE INDEX IF NOT EXISTS nac_month_active ON nac_agreements(closed,active)')
    c.execute('CREATE INDEX IF NOT EXISTS nac_by_reference ON nac_agreements(reference)')

def money(value):
    text=str(value or '').strip().replace('R$','').replace(' ','')
    if not text:return None
    if ',' in text:text=text.replace('.','').replace(',','.')
    try:
        result=Decimal(text)
        if not result.is_finite() or result<0 or result>Decimal('1000000000000'):raise ValueError('Valor acordado inválido.')
        return int((result*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))
    except InvalidOperation:raise ValueError('Valor acordado inválido.') from None

def day(value):
    value=str(value or '').strip()
    if not value:return ''
    for pattern in ('%Y-%m-%d','%d/%m/%Y','%d-%m-%Y','%Y-%m-%dT%H:%M:%S'):
        try:return datetime.strptime(value,pattern).date().isoformat()
        except ValueError:pass
    raise ValueError('Data inválida.')

def is_report(rows):return bool(rows) and 'responsavel pelo acordo' in {norm(v) for v in rows[0]}

def plan(connect,identity,admin,rows,c):
    from users_directory import list_users
    people={p['email']:p for p in roster(connect,include_inactive=True)};mapping={norm(p['name']):p['email'] for p in people.values()}
    with connect() as con:
        for u in list_users(con):
            people.setdefault(u['email'],{'email':u['email'],'name':display(u['name'])})
            mapping[norm(u['name'].split('|')[0])]=u['email']
    import nac_campaign
    mapping.update({label:email for label,email in nac_campaign.aliases().items() if email in people})
    mapping.update({'arruda adv':'external:arruda','arruda':'external:arruda','igor':'external:igor','acordo - igor ribeiro pereira':'external:igor','igor ribeiro pereira':'external:igor','igor pereira':'external:igor'})
    for participant in reporting_roster(connect):
        people.setdefault(participant['email'],participant)
        mapping.setdefault(norm(participant['name']),participant['email'])
    header={norm(v):i for i,v in enumerate(rows[0])}
    valid=[];updates=[];errors=[];duplicates=[];ignored=[];seen={}
    specs={'stage':'Etapa da Realização do Acordo','cell':'Célula','costCenter':'Centro de Custo','client':'Cliente','uf':'UF','segment':'Segmento','project':'Projeto','product':'Produto','strategy':'Estratégia','pay':'Tem Obrigação Pagar','do':'Tem Obrigação Fazer','processId':'Id Processo','process':'Número Processo','pa':'Id PA','hearing':'Data Audiencia','agreementDate':'Data Acordo Realizado','filledDate':'Data Preenchimento','phase':'Fase','processStatus':'Status Processo'}
    for number,row in enumerate(rows[1:],2):
        def get(label):
            i=header.get(norm(label));return str(row[i]).strip() if i is not None and i<len(row) else ''
        if not any(row):continue
        raw_name=get('Responsável pelo Acordo');email=mapping.get(norm(raw_name))
        if not raw_name:
            errors.append({'row':number,'error':'Informe o nome do responsável pelo acordo.'});continue
        if email not in people:
            email=historical_key(raw_name);people[email]={'email':email,'name':display(raw_name)}
        try:
            identifier=get('Id PA') or get('Id Processo')
            if not identifier or len(identifier)>100:raise ValueError('Id PA/Id Processo ausente ou inválido.')
            extra={key:get(label)[:300] for key,label in specs.items()};closed=day(extra['filledDate'] or extra['agreementDate'])
            if not closed or closed>today() or closed<'2000-01-01':raise ValueError('Data de preenchimento ausente, inválida ou futura.')
            for field in ('filledDate','agreementDate','hearing'):
                if extra[field]:extra[field]=day(extra[field])
            extra.update(amountCents=money(get('Valor Acordado')),source='realizados',responsible=raw_name)
            client=extra['client'] or extra['costCenter'] or extra['cell'];serialized=json.dumps(extra,ensure_ascii=False,sort_keys=True)
            candidate={'row':number,'email':email,'name':people[email]['name'],'date':closed,'reference':identifier,'client':client[:120],'note':'','extra':extra};key=norm(identifier)
            if key in seen:
                if seen[key]!=serialized:raise ValueError('Mesmo identificador aparece com dados diferentes no arquivo.')
                duplicates.append({'row':number,'reference':identifier});continue
            seen[key]=serialized;valid.append(candidate)
        except ValueError as e:errors.append({'row':number,'error':str(e)})
    return {'format':'relatorio_realizados','dateBasis':'Data Preenchimento','valid':valid,'updates':updates,'errors':errors,'duplicates':duplicates,'ignored':ignored,'ignoredCount':len(ignored),'totalRows':len(rows)-1,'sourceSheet':'Geral' if 'data acordo realizado' in header else 'Resultado'}

def commit(c,identity,plan):
    # Caller holds the NAC lock; validation, backup and replacement share one transaction.
    if plan['errors']:return 400,{'error':'Corrija as linhas inválidas. A base anterior foi preservada.',**plan}
    if not plan['valid']:return 400,{'error':'A planilha não contém acordos válidos. A base anterior foi preservada.'}
    now=time.time();agreements=[];details=[];links=[]
    # Keep campaign membership when the main monthly report refreshes the same cases.
    memberships={}
    if not plan.get('campaign'):
        import nac_campaign
        memberships={(norm(r['reference']),r['date'][:7]):nac_campaign.config()['id'] for r in nac_campaign.saved(c) if r['reference']}
    for r in plan['valid']:
        extra=dict(r.get('extra',{}));membership=memberships.get((norm(r['reference']),r['date'][:7]))
        if membership:extra['campaignId']=membership
        linked=plan.get('linkedAgreements',{}).get(r['reference']) if plan.get('campaign') else None
        if linked:
            previous=c.execute('SELECT data FROM nac_details WHERE agreement_id=?',(linked,)).fetchone()
            before=json.loads(previous[0]) if previous else {};extra={**before,**extra,'client':r['client'],'filledDate':r['date'],'responsible':r['name']}
            links.append((r,linked,extra));continue
        identifier=secrets.token_urlsafe(20)
        agreements.append((identifier,r['email'],r['name'],r['date'],r['reference'],r['client'],r['note'],identity['email'],now,now,1,'import-'+identifier))
        if extra:details.append((identifier,json.dumps(extra,ensure_ascii=False,sort_keys=True)))
    save_backup(c,identity,plan['revision'])
    months=plan['months']
    # Exact year/month scope; details are removed only for the affected agreements.
    if plan.get('campaign'):
        import nac_campaign
        for row in nac_campaign.saved(c):
            if row['date'][:7] not in months:continue
            c.execute('DELETE FROM nac_details WHERE agreement_id=?',(row['id'],))
            c.execute('DELETE FROM nac_agreements WHERE id=?',(row['id'],))
    else:
        for month in months:
            c.execute('DELETE FROM nac_details WHERE agreement_id IN (SELECT id FROM nac_agreements WHERE closed LIKE ?)',(month+'-%',))
            c.execute('DELETE FROM nac_agreements WHERE closed LIKE ?',(month+'-%',))
    for r,identifier,extra in links:
        c.execute('UPDATE nac_agreements SET email=?,name=?,closed=?,reference=?,client=?,note=?,updated=? WHERE id=?',(r['email'],r['name'],r['date'],r['reference'],r['client'],r['note'],now,identifier))
        c.execute('INSERT INTO nac_details VALUES (?,?) ON CONFLICT (agreement_id) DO UPDATE SET data=excluded.data',(identifier,json.dumps(extra,ensure_ascii=False,sort_keys=True)))
    for start in range(0,len(agreements),50):
        batch=agreements[start:start+50]
        c.execute('INSERT INTO nac_agreements VALUES '+','.join(['('+','.join(['?']*12)+')']*len(batch)),tuple(v for row in batch for v in row))
    for start in range(0,len(details),100):
        batch=details[start:start+100]
        c.execute('INSERT INTO nac_details VALUES '+','.join(['(?,?)']*len(batch)),tuple(v for row in batch for v in row))
    c.execute('UPDATE nac_meta SET revision=revision+1 WHERE id=1')
    return 200,{'ok':True,'mode':plan['mode'],'months':plan['months'],'preserved':plan['preservedCount'],'imported':len(agreements)+len(links),'linked':len(links),'total':len(agreements)+len(links),'removed':plan['removedCount'],'skipped':len(plan['duplicates']),'revision':plan['revision']+1}

def save_backup(c,identity,revision):
    backup={'agreements':[list(r) for r in c.execute('SELECT * FROM nac_agreements').fetchall()],
            'details':[list(r) for r in c.execute('SELECT * FROM nac_details').fetchall()], 'revision':revision}
    c.execute('INSERT INTO nac_import_backups VALUES (?,?,?,?)',(secrets.token_urlsafe(20),time.time(),identity['email'],json.dumps(backup,ensure_ascii=False)))

def recovery(connect,identity,data):
    action=data['action']
    with connect() as c:
        if action=='restore_commit':lock(c)
        revision=c.execute('SELECT revision FROM nac_meta WHERE id=1').fetchone()[0]
        current_months={r[0][:7] for r in c.execute('SELECT closed FROM nac_agreements').fetchall()}
        if action=='backups':
            backups=[]
            for identifier,created,actor,raw in c.execute('SELECT id,created,actor,data FROM nac_import_backups ORDER BY created DESC').fetchall():
                snapshot=json.loads(raw);counts=Counter(r[3][:7] for r in snapshot['agreements'] if r[10])
                backups.append({'id':identifier,'created':created,'actor':actor,'count':sum(counts.values()),'months':dict(sorted(counts.items())),'missingMonths':sorted(set(counts)-current_months)})
            return 200,{'backups':backups,'revision':revision}
        identifier=data.get('backupId')
        if not isinstance(identifier,str) or len(identifier)>100:raise ValueError('Selecione uma cópia de segurança.')
        found=c.execute('SELECT data FROM nac_import_backups WHERE id=?',(identifier,)).fetchone()
        if not found:return 404,{'error':'Cópia de segurança não encontrada.'}
        snapshot=json.loads(found[0]);months=sorted({r[3][:7] for r in snapshot['agreements']}-current_months)
        agreements=[r for r in snapshot['agreements'] if r[3][:7] in months]
        summary={'backupId':identifier,'months':months,'restoreCount':sum(bool(r[10]) for r in agreements),'revision':revision}
        if action=='restore_preview':return 200,summary
        if data.get('confirmRecovery') is not True or type(data.get('revision')) is not int or data['revision']!=revision:
            return 409,{'error':'A base mudou. Analise a recuperação novamente.'}
        if not agreements:return 400,{'error':'Esta cópia não tem meses ausentes para recuperar. Nenhum mês existente será alterado.'}
        # Avoid stale identifiers/request keys colliding with records in preserved months.
        save_backup(c,identity,revision);id_map={}
        for r in agreements:
            r=list(r);old_id=r[0];r[0]=secrets.token_urlsafe(20);r[11]='restore-'+r[0];id_map[old_id]=r[0]
            c.execute('INSERT INTO nac_agreements VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',tuple(r))
        for old_id,detail in snapshot.get('details',[]):
            if old_id in id_map:c.execute('INSERT INTO nac_details VALUES (?,?)',(id_map[old_id],detail))
        c.execute('UPDATE nac_meta SET revision=revision+1 WHERE id=1')
        return 200,{'ok':True,**summary,'revision':revision+1}

def dashboard(connect,month,participant='',client='',campaign=''):
    from nac_addon import month_value
    month=month_value(month);allowed={p['email']:p['name'] for p in reporting_roster(connect,month)}
    with connect() as c:
        rows=c.execute('SELECT a.id,a.email,a.name,a.closed,a.reference,a.client,d.data FROM nac_agreements a LEFT JOIN nac_details d ON d.agreement_id=a.id WHERE a.active=1 AND a.closed LIKE ? ORDER BY a.closed DESC,a.id',(month+'-%',)).fetchall()
    import nac_campaign
    if campaign:
        if campaign!=nac_campaign.config()['id']:raise ValueError('Campanha inválida.')
        allowed.update({p['email']:p['name'] for p in nac_campaign.participants(connect)})
    campaign_ids=None
    if campaign:
        with connect() as c:campaign_ids={r['id'] for r in nac_campaign.saved(c)}
        allowed.update({p['email']:p['name'] for p in reporting_roster(connect)})
        allowed.update({p['email']:p['name'] for p in nac_campaign.participants(connect)})
        with connect() as c:
            rows=c.execute('SELECT a.id,a.email,a.name,a.closed,a.reference,a.client,d.data FROM nac_agreements a LEFT JOIN nac_details d ON d.agreement_id=a.id WHERE a.active=1 AND (a.closed=? OR d.data LIKE ?) ORDER BY a.closed DESC,a.id',(nac_campaign.config()['date'],'%'+campaign+'%')).fetchall()
    records=[]
    for r in rows:
        extra=json.loads(r[6]) if r[6] else {}
        if campaign:
            key=r[1] if r[1] in allowed else nac_campaign.alias_name(extra.get('responsible',r[2]),allowed) or r[1]
            if key!=r[1]:r=(r[0],key,*r[2:])
        if r[1] not in allowed:continue
        if campaign and r[0] not in campaign_ids:continue
        records.append({'id':r[0],'email':r[1],'name':allowed[r[1]],'date':r[3],'reference':r[4],'client':r[5],**extra})
    clients=sorted({r['client'] for r in records if r.get('client')})
    records=[r for r in records if (not participant or r['email']==participant) and (not client or r['client']==client)]
    values=[r['amountCents'] for r in records if r.get('amountCents') is not None];total=sum(values)
    def group(field):
        counts={}
        for r in records:
            label=r.get(field) or 'Não informado';v=counts.setdefault(label,{'label':label,'count':0,'amountCents':0});v['count']+=1;v['amountCents']+=r.get('amountCents') or 0
        return sorted(counts.values(),key=lambda x:(-x['count'],x['label']))
    return {'month':month,'dateBasis':'Data Preenchimento','total':len(records),'amountCents':total,'amountCount':len(values),'averageCents':round(total/len(values)) if values else None,'withoutAmount':len(records)-len(values),'withPay':sum(norm(r.get('pay',''))=='sim' for r in records),'withDo':sum(norm(r.get('do',''))=='sim' for r in records),'stages':group('stage'),'clients':group('client'),'states':group('uf'),'cells':group('cell'),'costCenters':group('costCenter'),'segments':group('segment'),'projects':group('project'),'products':group('product'),'strategies':group('strategy'),'phases':group('phase'),'processStatuses':group('processStatus'),'daily':sorted(group('date'),key=lambda x:x['label']),'negotiators':group('name'),'clientOptions':clients,'records':records[:100],'reported':sum(r.get('source')=='realizados' for r in records)}
