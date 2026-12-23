"""Leitura limitada de DOCX: texto e imagens; nunca executa macros, links ou HTML."""
import io,zipfile,posixpath,hashlib,secrets,re,struct
from xml.etree import ElementTree as E
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
V='urn:schemas-microsoft-com:vml'
MC='http://schemas.openxmlformats.org/markup-compatibility/2006'
MAX_FILE=12*1024*1024

def uid():return secrets.token_hex(16)
def xml(raw):
 if len(raw)>8*1024*1024 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise ValueError('XML do Word não suportado.')
 return E.fromstring(raw)
def image_mime(raw):
 if raw.startswith(b'\x89PNG\r\n\x1a\n'):
  if len(raw)<24:return None
  w,h=struct.unpack('>II',raw[16:24])
  if w*h>40000000 or not w or not h:raise ValueError('Imagem com dimensões muito grandes.')
  return 'image/png'
 if raw.startswith(b'\xff\xd8\xff'):return 'image/jpeg'
 if raw[:6] in (b'GIF87a',b'GIF89a'):return 'image/gif'
 if raw[:4]==b'RIFF' and raw[8:12]==b'WEBP':return 'image/webp'
 return None

def parse(raw,name,seed=False):
 if not raw or len(raw)>MAX_FILE or not name.lower().endswith('.docx'):raise ValueError('Envie um arquivo DOCX de até 12 MB.')
 try:
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   info=z.infolist()
   if len(info)>2500 or sum(i.file_size for i in info)>65*1024*1024 or any(i.flag_bits&1 for i in info):raise ValueError('Arquivo Word muito grande ou protegido por senha.')
   root=xml(z.read('word/document.xml'));rels={r.get('Id'):r for r in xml(z.read('word/_rels/document.xml.rels'))} if 'word/_rels/document.xml.rels' in z.namelist() else {};body=root.find('{'+W+'}body')
   if body is None:raise ValueError('O documento não possui conteúdo legível.')
   parents={c:p for p in root.iter() for c in p}
   def ancestors(node):
    while node in parents:node=parents[node];yield node
   def visible(node):return not any(a.tag in ('{'+W+'}txbxContent','{'+W+'}del','{'+MC+'}Fallback') for a in ancestors(node))
   sections=[{'id':uid(),'title':'Visão geral','blocks':[]}];assets=[];seen={};warnings=[];total_text=0
   seed_titles=[('PASSO A PASSO PARA','Solicitação e prazos'),('Conferir todas as informações','Conferência das informações'),('Com as informações validadas','Seleção e preenchimento do modelo'),('Finalização do chamado','Validação e observações'),('Passo a passo para o envio','Comunicação para assinatura'),('Com o documento preenchido','Assinaturas na Lexio'),('HISTÓRICO DE REVISÕES','Histórico do documento original')]
   for p in body.iter('{'+W+'}p'):
    if not visible(p):continue
    text=''.join(n.text or ('\n' if n.tag=='{'+W+'}br' else '\t' if n.tag=='{'+W+'}tab' else '') for n in p.iter() if n.tag in ('{'+W+'}t','{'+W+'}br','{'+W+'}tab') and visible(n)).strip()
    total_text+=len(text)
    if total_text>250000:raise ValueError('O texto excede 250 mil caracteres. Divida o POP em documentos menores.')
    style=p.find('./{'+W+'}pPr/{'+W+'}pStyle');heading=bool(style is not None and any(s in style.get('{'+W+'}val','').lower() for s in ('heading','titulo','ttulo')))
    new_title=next((t for prefix,t in seed_titles if text.startswith(prefix)),None) if seed else text[:140] if heading else None
    if new_title and sections[-1]['title']!=new_title and len(sections)<60:sections.append({'id':uid(),'title':new_title,'blocks':[]})
    if len(sections[-1]['blocks'])>=150 and len(sections)<60:sections.append({'id':uid(),'title':'Continuação do procedimento','blocks':[]})
    if text:sections[-1]['blocks'].append({'id':uid(),'type':'text','text':text})
    for n in p.iter():
     if not visible(n):continue
     relid=n.get('{'+R+'}embed') if n.tag=='{'+A+'}blip' else n.get('{'+R+'}id') if n.tag=='{'+V+'}imagedata' else None
     if not relid or any(a.tag=='{'+WP+'}anchor' and a.get('behindDoc')=='1' for a in ancestors(n)):continue
     rel=rels.get(relid)
     if rel is None or rel.get('TargetMode')=='External':continue
     target=posixpath.normpath(posixpath.join('word',rel.get('Target','')))
     if not target.startswith('word/media/') or target not in z.namelist():continue
     image=z.read(target);mime=image_mime(image)
     if not mime:
      warnings.append('Uma imagem não pôde ser convertida para a leitura web. Confira o Word original.');continue
     if len(image)>5*1024*1024:raise ValueError('Uma imagem excede 5 MB. Reduza a imagem antes de importar.')
     sha=hashlib.sha256(image).hexdigest()
     if sha not in seen:
      if len(assets)>=80:raise ValueError('O Word excede o limite de 80 imagens.')
      seen[sha]=uid();assets.append({'id':seen[sha],'name':posixpath.basename(target),'mime':mime,'raw':image})
     sections[-1]['blocks'].append({'id':uid(),'type':'image','asset':seen[sha],'caption':'Imagem do documento original'})
   sections=[s for s in sections if s['blocks']]
   if not sections:raise ValueError('Não foi possível encontrar texto ou imagens no documento.')
   if sum(len(s['blocks']) for s in sections)>1200:raise ValueError('Documento com muitas etapas. Divida o POP.')
   return {'sections':sections,'assets':assets,'warnings':list(dict.fromkeys(warnings))}
 except (zipfile.BadZipFile,KeyError,E.ParseError,RuntimeError) as e:raise ValueError('O arquivo não é um DOCX válido ou está protegido.') from e
