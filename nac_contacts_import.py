"""Leitura conservadora de contatos B2. Formato não comprova titularidade ou resposta."""
import csv,hashlib,io,json,posixpath,re,unicodedata,zipfile
from collections import Counter
from xml.etree import ElementTree as ET
DDD=set('11 12 13 14 15 16 17 18 19 21 22 24 27 28 31 32 33 34 35 37 38 41 42 43 44 45 46 47 48 49 51 53 54 55 61 62 63 64 65 66 67 68 69 71 73 74 75 77 79 81 82 83 84 85 86 87 88 89 91 92 93 94 95 96 97 98 99'.split())
def norm(s):return ' '.join(''.join(c for c in unicodedata.normalize('NFD',str(s or '')) if not unicodedata.combining(c)).casefold().split())
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def phone(raw):
 raw=str(raw or '').strip();digits=re.sub(r'\D','',raw)
 # Do not treat platform identifiers, extensions, or multiple numbers as phone confirmations.
 if '@' in raw or re.search('[A-Za-z]',raw):return {'raw':raw,'number':digits,'key':'raw:'+norm(raw),'quality':'review','reason':'Identificador ou texto: conferir o número real.'}
 if len(digits) in (10,11):digits='55'+digits
 if len(digits) in (12,13) and digits.startswith('55') and digits[2:4] in DDD:
  local=digits[4:];compatible=(len(local)==9 and local[0]=='9') or (len(local)==8 and local[0] in '2345')
  return {'raw':raw,'number':digits,'key':digits,'quality':'compatible' if compatible else 'review','reason':'Formato brasileiro compatível; existência não verificada.' if compatible else 'Quantidade de dígitos compatível, mas prefixo precisa de conferência.'}
 return {'raw':raw,'number':digits,'key':'raw:'+norm(raw),'quality':'review','reason':'País, DDD ou quantidade de dígitos precisa de conferência.'}
def person(label,point):
 original=str(label or '').strip();name=original
 # Remove only a trailing telephone/identifier, not internal digits or OAB text.
 name=re.sub(r'\s*\+?\d[\d\s().-]{8,}(?:@\w+)?\s*$','',name).strip()
 if not re.search(r'[A-Za-zÀ-ÿ]',name):name=''
 kind='pending'
 if re.match(r'^\s*(?:ADV(?:OGAD[OA])?|DR[AO]?)\b',name,re.I):
  kind='lawyer_hint';name=re.sub(r'^\s*(?:ADV(?:OGAD[OA])?|DR[AO]?)\b[.\s:–—-]*','',name,flags=re.I).strip()
 elif re.match(r'^\s*(?:AUTOR[AO]?|REQUERENTE|PARTE|CLIENTE)\b',name,re.I):kind='party_hint'
 elif re.search(r'\b(?:SUPORTE|ATENDIMENTO|CENTRAL|SAC)\b',name,re.I):kind='other_hint'
 if not name:return {'name':'Sem identificação · '+(point['number'][-4:] or 'sem número'),'key':'unknown:'+point['key'],'kind':'unknown','original':original}
 return {'name':name,'key':'name:'+norm(name),'kind':kind,'original':original}
def rows_from_file(name,raw):
 if len(raw)>12*1024**2:raise ValueError('Use um arquivo de até 12 MB.')
 if name.lower().endswith('.csv'):
  try:text=raw.decode('utf-8-sig')
  except UnicodeDecodeError:text=raw.decode('cp1252')
  first=text.splitlines()[0] if text.splitlines() else ''
  rows=[]
  for row in csv.reader(io.StringIO(text),delimiter=';' if first.count(';')>=first.count(',') else ','):
   if len(row)>40 or len(rows)>=50001:raise ValueError('Limite de 50 mil linhas e 40 colunas.')
   rows.append(row)
  return rows
 if not name.lower().endswith('.xlsx'):raise ValueError('Envie .xlsx ou CSV. Não envie macros.')
 ns={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
 try:
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   if len(z.infolist())>1500 or sum(i.file_size for i in z.infolist())>90*1024**2:raise ValueError('Planilha muito grande após descompactação.')
   def xml(path):
    b=z.read(path)
    if b'<!DOCTYPE' in b.upper() or b'<!ENTITY' in b.upper():raise ValueError('XML não permitido.')
    return ET.fromstring(b)
   wb=xml('xl/workbook.xml');sheet=wb.find('m:sheets/m:sheet',ns)
   if sheet is None:raise ValueError('A primeira aba não foi encontrada.')
   rid=sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id');rels=xml('xl/_rels/workbook.xml.rels');target=next((r.get('Target') for r in rels if r.get('Id')==rid and r.get('TargetMode')!='External'),None)
   if not target:raise ValueError('Aba não encontrada.')
   target=posixpath.normpath(target.lstrip('/') if target.startswith('/') else 'xl/'+target)
   if not target.startswith('xl/worksheets/'):raise ValueError('Caminho da aba inválido.')
   shared=[''.join(s.itertext()) for s in xml('xl/sharedStrings.xml')] if 'xl/sharedStrings.xml' in z.namelist() else []
   results=[]
   sheet_bytes=z.read(target)
   if b'<!DOCTYPE' in sheet_bytes.upper() or b'<!ENTITY' in sheet_bytes.upper():raise ValueError('XML não permitido.')
   for _,row in ET.iterparse(io.BytesIO(sheet_bytes),events=('end',)):
    if row.tag!='{'+ns['m']+'}row':continue
    values=[]
    for cell in row.findall('m:c',ns):
     letters=re.sub('[^A-Z]','',cell.get('r',''));col=0
     for c in letters:col=col*26+ord(c)-64
     if not 1<=col<=40:raise ValueError('Limite de 40 colunas.')
     while len(values)<col:values.append('')
     value=cell.find('m:v',ns);v=value.text or '' if value is not None else ''
     if cell.find('m:f',ns) is not None:raise ValueError('A planilha contém fórmulas. Cole como valores antes de importar.')
     if cell.get('t')=='s':v=shared[int(v)]
     elif cell.get('t')=='inlineStr':v=''.join(cell.find('m:is',ns).itertext()) if cell.find('m:is',ns) is not None else ''
     values[col-1]=v
    results.append(values);row.clear()
    if len(results)>50001:raise ValueError('Importe até 50 mil linhas por vez.')
   return results
 except (zipfile.BadZipFile,KeyError,IndexError,ET.ParseError,TypeError) as e:raise ValueError('Não foi possível ler o Excel. Use .xlsx ou CSV UTF-8.') from e

def prepare(name,raw):
 rows=rows_from_file(name,raw)
 if not rows:raise ValueError('Planilha vazia.')
 headers=[str(v or '').strip() for v in rows[0]];lookup={norm(h):i for i,h in enumerate(headers)}
 def find(*names):return next((lookup[norm(n)] for n in names if norm(n) in lookup),None)
 number_col=find('Número','Telefone','Celular');name_col=find('Cliente','Nome do advogado','Advogado','Nome')
 if number_col is None or name_col is None:raise ValueError('Inclua as colunas Cliente e Número (ou Advogado e Telefone).')
 result=[];seen=set();people={};points={};counts=Counter();duplicates=0
 for line,values in enumerate(rows[1:],2):
  if not any(str(v or '').strip() for v in values):continue
  data={h:str(values[i] or '').strip() for i,h in enumerate(headers) if i<len(values)}
  if any(len(v)>4000 for v in data.values()):raise ValueError('Uma célula excede 4.000 caracteres.')
  number=values[number_col] if number_col<len(values) else '';label=values[name_col] if name_col<len(values) else ''
  p=phone(number);who=person(label,p);signature=digest(json.dumps(data,sort_keys=True,ensure_ascii=False));key='b2:'+signature
  if key in seen:duplicates+=1;continue
  seen.add(key);person_id=digest(who['key']);point_id=digest(person_id+'|'+p['key']);who['id']=person_id;p.update(id=point_id,personId=person_id)
  people.setdefault(person_id,who);points.setdefault(point_id,p)
  def get(*names):
   i=find(*names);return str(values[i] or '').strip() if i is not None and i<len(values) else ''
  result.append({'id':key,'pointId':point_id,'ticket':get('ID'),'client':str(label),'agent':get('Último agente'),'tag':get('Etiqueta'),'result':get('Resultado'),'state':get('Estado'),'opened':get('Data'),'closed':get('Data de fechamento'),'data':data})
  counts['rows']+=1
 summary={'rows':len(result),'duplicateRows':duplicates,'people':len(people),'points':len(points),'compatible':sum(p['quality']=='compatible' for p in points.values()),'review':sum(p['quality']!='compatible' for p in points.values()),'unidentified':sum(p['kind']=='unknown' for p in people.values()),'lawyerHints':sum(p['kind']=='lawyer_hint' for p in people.values()),'otherHints':sum(p['kind'] in ('party_hint','other_hint') for p in people.values()),'namedPending':sum(p['kind']=='pending' for p in people.values()),'warning':'Fechamento por inatividade não comprova falta de resposta. Nome importado não comprova vínculo com advogado.'}
 if not result:raise ValueError('Não há registros para importar.')
 return {'people':list(people.values()),'points':list(points.values()),'rows':result,'summary':summary}
