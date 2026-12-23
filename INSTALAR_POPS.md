# POPs e Conhecimento — módulo adicional da Central CJ

Este pacote contém a aplicação real: biblioteca por núcleo, busca no conteúdo, importação DOCX, edição, revisão, publicação, histórico, ciência de leitura, perguntas opcionais e progresso individual. Os dados e arquivos ficam no banco compartilhado já utilizado pela Central.

## 1. Enviar os arquivos ao GitHub

Extraia o ZIP e envie **todo o conteúdo** para a raiz do repositório atual da Central, ao lado de `server.py` e `nac_entry.py`:

```text
pops_entry.py
pops_addon.py
pops_store.py
pops_docx.py
INSTALAR_POPS.md
pops/
  index.html
  style.css
  app.js
  central-nav.js
  coordenacao-original.docx
```

Mantenha os arquivos atuais. Não substitua o `index.html` da Central pelo `pops/index.html`. A pasta `pops` deve ficar com este nome, sem outra pasta intermediária. Não basta enviar o ZIP ao GitHub; envie os arquivos extraídos.

O Word incluído é o arquivo real enviado nesta conversa. Não contém registros de teste. Mantenha o mesmo controle de acesso do repositório usado para os demais materiais internos da Central.

## 2. Alterar a entrada no Render

No serviço atual, em **Settings → Build & Deploy → Start Command**, use:

```text
gunicorn pops_entry:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
```

Salve e faça deploy do último commit. O Build Command continua `pip install -r requirements.txt`. Mantenha o banco e as variáveis de ambiente existentes. Este módulo usa bibliotecas padrão do Python e **não acrescenta dependências** ao requirements.

A nova entrada encaminha todas as rotas antigas à aplicação que já existe:

- Se `seating_entry.py` estiver instalado, preserva a cadeia **POPs → Lugares da sala → NAC → Central**.
- Se Lugares ainda não estiver instalado, preserva **POPs → NAC → Central**.
- Não substitui `server.py`, `nac_entry.py`, `seating_entry.py`, os arquivos do NAC/GOL, resultados, RAI, férias, pessoas, login ou as permissões existentes.
- Não altere o comando para `server:application`: isso deixaria os complementos de fora.

Se você utiliza outra entrada personalizada mais recente, pode definir `POPS_BASE_MODULE` com o nome dela, sem `.py` e sem `:application`. Essa opção é somente para projetos com uma cadeia diferente das duas acima. Nunca configure `POPS_BASE_MODULE=pops_entry`.

## 3. Abrir o novo módulo

Entre normalmente na Central e atualize a página após o deploy. Aparecerá **POPs e Conhecimento** na barra de módulos, junto aos demais botões. O endereço direto é **`/pops`**, no domínio atual da Central.

A página reutiliza o usuário identificado pela Central. O módulo não cria outro login nem muda a autenticação existente.

A biblioteca da equipe começa sem publicações: o POP da Coordenação está incluído em **Gestão e revisão**, como rascunho aguardando conferência. Ele não é publicado automaticamente nem recebe uma aprovação inventada.

## 4. Primeiro acesso administrativo

1. Entre com o perfil do administrador principal e ative **Administrar**, com a senha administrativa já existente.
2. Volte ao módulo **POPs e Conhecimento**. A aba **Gestão e revisão** e o botão **Gerenciar núcleos** ficam disponíveis.
3. Para outros administradores, o admin principal pode conceder a nova permissão **POPs e Conhecimento** no painel de permissões já existente da Central. A chave técnica é `pops`. Ela não é concedida automaticamente aos demais admins legados.
4. Em **Gerenciar núcleos**, escolha quem pode **editar** e quem pode **revisar/aprovar** os POPs de cada núcleo. Os cadastros vêm do diretório atual da Central.

Quem foi designado editor ou revisor de um núcleo utiliza seu perfil normal, sem receber administração dos outros módulos nem precisar da senha geral de admin. A administração geral dos POPs exige a permissão `pops` e a sessão administrativa com senha.

Os núcleos iniciais são Coordenação, NAC, Pauta, Publicações, Cadastro, Tratamento de Piscina e Gestão de Correspondentes. O admin pode renomear e cadastrar outros. As lideranças não são escolhidas automaticamente pelo título do cargo: o admin define explicitamente os responsáveis, evitando atribuições incorretas.

## 5. Conferir e publicar o POP da Coordenação

Abra **Gestão e revisão → Elaboração de Procurações e Substabelecimentos → Editar rascunho**.

O conteúdo foi separado em oito etapas: visão geral; solicitação e prazos; conferência das informações; seleção e preenchimento do modelo; validação e observações; comunicação para assinatura; assinaturas na Lexio; histórico do documento original. Os textos e as imagens das instruções foram preservados. Imagens decorativas de fundo e alternativas técnicas duplicadas do Word não entram nas etapas. O Word completo permanece disponível para download.

Antes de enviar para revisão:

- Defina **código, responsável e próxima revisão**.
- Confira o texto, as imagens, os caminhos de rede e as orientações atuais. O importador não valida a atualidade operacional de GLPI, Lexio ou dos modelos.
- Resolva as pendências sinalizadas na tela e escreva uma conclusão em cada uma. O original tem cabeçalho de “Agendamento de Prazos”, conteúdo de Procurações/Substabelecimentos e menciona cinco opções de contrato enquanto lista quatro. Essas questões não foram corrigidas por suposição.
- Ajuste efetivamente o conteúdo quando necessário, além de registrar a conclusão da conferência.
- Escolha se exige ciência de leitura, o público e se exige respostas às perguntas de compreensão. Há três perguntas preparadas com base no texto, mas a exigência de avaliação começa desativada.
- Clique em **Salvar agora** e **Enviar para revisão**.

O revisor abre a versão pela aba Gestão e revisão. Pode **Devolver para ajustes**, com justificativa, ou **Aprovar e publicar**, confirmando que verificou conteúdo, imagens/referências e dados de controle.

A regra é a revisão por outra pessoa: quem fez a última edição não aprova a própria versão. Se houver somente o administrador principal disponível, ele pode usar a exceção explícita exibida na aprovação e registrar justificativa com pelo menos 30 caracteres. A exceção fica no histórico de atividades. Outros revisores não têm essa exceção.

## 6. Como atualizar sem perder a versão vigente

- Em um POP publicado, clique em **Nova versão**. Isso copia o conteúdo para um rascunho de revisão. A equipe continua vendo a versão anterior aprovada.
- Para atualizar a partir de outro Word, use **Revisão em Word** no POP publicado. O novo arquivo é importado em uma nova versão. Não substitui outros POPs ou versões publicadas. Revise novamente as etapas, perguntas e configurações antes de enviar para aprovação.
- Existe somente uma revisão em andamento por POP. Não é possível criar outra por cima dela.
- O editor oferece salvamento automático após uma breve pausa e **Salvar agora**. Mudanças de outra pessoa geram aviso de conflito; não são sobrescritas silenciosamente.
- Ao publicar, a versão anterior continua no histórico. As ciências e o progresso permanecem vinculados à versão lida. A nova versão exige nova ciência quando a leitura for obrigatória.
- **Arquivar** tira o POP da biblioteca da equipe e preserva seu histórico. O admin pode restaurá-lo. Não há exclusão permanente pela interface.

A biblioteca consulta alterações automaticamente a cada **15 segundos**, enquanto a aba está visível. Não é conexão instantânea por WebSocket. Quando uma nova versão é publicada com o leitor aberto, aparece um aviso para consultar a versão atual; o conteúdo em leitura não muda sozinho.

## 7. Uso pela equipe

- Pesquisar por título, código, palavras-chave, sistemas ou texto das etapas. A busca ignora diferenças de acento e caixa e aceita múltiplas palavras.
- Filtrar por núcleo e consultar **Minhas leituras**.
- Seguir as etapas, ampliar imagens, copiar textos e consultar os anexos.
- Marcar as etapas conferidas. Esse progresso é individual e fica salvo no banco, inclusive ao trocar de computador. Não é usado como comprovação de execução de um serviço jurídico.
- Confirmar a ciência da versão. Se a avaliação estiver habilitada, acertar todas as perguntas antes da confirmação.
- Usar **Imprimir** para imprimir a página vigente ou salvar a consulta como PDF pelo navegador.

Os responsáveis pelo núcleo acompanham as confirmações, as pendências e a quantidade de etapas conferidas. Podem exportar esse acompanhamento em CSV. A equipe geral não recebe os relatórios de leitura das outras pessoas.

## 8. Importar novos POPs e anexos

**Importar Word** cria um novo POP em rascunho no núcleo selecionado. Aceita `.docx` de até **12 MB**. Texto e imagens são extraídos; formatação de página, caixas de texto, objetos incorporados, alguns tipos de imagem e tabelas complexas podem precisar de organização manual. Textos que estão dentro de imagens não passam por OCR e não entram na busca automaticamente. Inclua palavras-chave e transcreva as orientações importantes no editor.

É obrigatório conferir a importação no Word de origem antes de publicar. O arquivo original fica salvo como referência. As edições realizadas na Central alteram a página do procedimento, mas não reescrevem o Word original. Portanto, o Word baixado é identificado como referência de importação, não como exportação atualizada.

No editor, é possível incluir, retirar e reordenar etapas e blocos de texto/imagem. **Anexos de apoio** aceita PDF, DOCX e imagens. Arquivos até 12 MB; imagens até 5 MB. Para selecionar múltiplos responsáveis ou integrantes, use Ctrl/Cmd + clique no computador.

## 9. Dados, preservação e conferência da instalação

Todas as tabelas novas usam o prefixo `cj_pops_`: meta, nuclei, documents, versions, files, audit, reads, progress e csrf. O módulo não apaga nem substitui tabelas dos outros módulos. Textos, vínculos e anexos ficam no mesmo banco compartilhado, sem depender do disco temporário do Render.

O POP da Coordenação é importado uma única vez. Novos deploys não restauram o rascunho original por cima das suas edições. Não é necessário reinserir a base nem trocar `DATABASE_URL`.

Depois do deploy, confira:

1. Acesso normal aos módulos antigos, incluindo NAC/GOL, resultados, RAI e férias; Lugares, se instalado.
2. Perfil comum acessando apenas os POPs publicados, sem edição.
3. Admin encontrando o POP da Coordenação em Gestão e revisão.
4. Editor/revisor acessando somente os núcleos designados.
5. Arquivo original e imagens abrindo após a publicação.
6. Ciência de um usuário aparecendo no acompanhamento da mesma versão.

O pacote foi validado em ambiente local isolado, com perfis e banco de teste: permissões por núcleo, proteção de rascunhos e anexos, revisão/publicação, conflito de edições, ciência por versão, perguntas de compreensão, progresso persistente, busca, importação, navegação e layout responsivo. O núcleo original completo e as credenciais de produção não estavam disponíveis para um deploy real nesta conversa. Os testes de integração preservaram o encaminhamento das rotas existentes e a cadeia com Lugares. Faça a conferência acima na sua instalação.

## 10. Se precisar voltar à entrada anterior

Restaure no Render o Start Command que usava antes: `seating_entry:application` se instalou Lugares, ou `nac_entry:application` se não instalou, mantendo as mesmas opções do Gunicorn. Os dados de POPs permanecem no banco para reativação posterior. Não remova tabelas nem restaure uma base antiga para desfazer somente este módulo.
