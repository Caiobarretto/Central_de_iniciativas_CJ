# Agenda de contatos NAC — instalação e uso

Entrega adicional à Central CJ, preparada sobre o repositório consultado em 30/12/2026 (commit a33fcfb). Não foi instalada no Render nem no banco de produção. A planilha foi analisada e testada em banco temporário isolado.

## 1. Arquivos para o GitHub

Envie o conteúdo deste pacote para o mesmo repositório da Central, preservando as pastas:

| Arquivo / pasta | Ação |
| --- | --- |
| `pops_entry.py` | Substituir o arquivo atual da raiz. É a integração das novas rotas e do botão no NAC. |
| `nac_contacts.py` | Novo arquivo na raiz: acesso, histórico e banco. |
| `nac_contacts_import.py` | Novo arquivo na raiz: leitura do Excel e CSV. |
| `agenda_nac/index.html` | Novo arquivo nesta pasta. |
| `agenda_nac/style.css` | Novo arquivo nesta pasta. |
| `agenda_nac/app.js` | Novo arquivo nesta pasta. |
| `validacao_agenda_nac/` | Testes opcionais para execução local. |

Mantenha os demais arquivos existentes. Este pacote não substitui o index da Central, NAC, POPs, férias, resultados, autenticação, lista de admins ou permissões. `workspace_ui.py` e `requirements.txt` não precisam ser alterados.

A instalação pressupõe a Central existente, com `pops_entry`, `workspace_ui`, `fast_db`, `module_permissions` e os demais módulos já instalados. Este ZIP é uma atualização, não um site completo independente.

## 2. Render

Mantenha as variáveis atuais, inclusive `DATABASE_URL`, senhas e URL pública. Não altere a URL do banco por causa desta atualização.

Comando de inicialização da Central com POPs:

```sh
gunicorn pops_entry:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
```

Se esse já é seu comando, mantenha-o. Aguarde o deploy dos arquivos. As tabelas `nac_contacts_*` são criadas automaticamente no mesmo PostgreSQL da Central, sem apagar tabelas existentes.

Não configure `AGENDA_NAC_ACCESS` agora: o padrão já é **somente admin NAC**. Se essa variável já existir, deixe seu valor como `admin`.

## 3. Onde acessar e carregar a base

1. Entre na Central com seu perfil e abra **Administrar**, usando a senha administrativa existente.
2. Acesse **Painel NAC**. Ao lado das ações do painel aparece **Agenda de contatos**.
3. Abra **Importar base**, selecione a planilha B2 enviada nesta conversa e clique em **Analisar planilha**.
4. Confira os totais e clique em **Confirmar importação compartilhada**.
5. A agenda estará preenchida para os administradores com permissão NAC. O acesso direto é `/nac/agenda` no mesmo domínio da Central.

O botão exige a permissão NAC e uma sessão administrativa ativa. Selecionar um perfil de admin sem entrar em Administrar não basta. Isso mantém a lógica de acesso atual.

**Importe o Excel pela agenda, não pelo GitHub.** O ZIP não contém nomes nem telefones extraídos da sua planilha. Os contatos são privados e ficam no banco da aplicação.

## 4. Como a base é organizada

- Busca por nome, telefone e OAB; filtros de vínculo e situação.
- Cada cadastro reúne os números vinculados e o histórico B2 correspondente.
- O nome importado não prova que a pessoa é advogada. Prefixos como ADV geram uma indicação para conferência, autores/partes e suporte são sinalizados separadamente.
- Cadastros sem nome ficam identificados pelos últimos dígitos do contato. Eles não são reunidos todos em uma única pessoa.
- Nomes normalizados iguais são agrupados na importação. Confira possíveis homônimos por OAB e vínculo antes de utilizar.
- É possível editar nome, OAB e vínculo, acrescentar outro número e mover um número para um cadastro existente. O histórico acompanha o número. Se o destino já contém o mesmo contato, a operação é recusada para não misturar históricos automaticamente.
- O telefone original e os dados de origem são preservados. Números longos ou identificadores não são truncados para parecerem válidos.

A importação é cumulativa: registros idênticos não se repetem e as avaliações manuais não são sobrescritas. Ela não altera as planilhas de acordos nem os meses do NAC.

## 5. Avaliações e reutilização

| Ação | Significado |
| --- | --- |
| 👍 Contato confirmado | Alguém conferiu o número. Não afirma que houve resposta. |
| 👍 Respondeu | A equipe recebeu retorno na data informada. |
| 👎 Sem retorno | Tentativa sem resposta naquela data; não prova que o número é inválido. |
| 👎 Número errado | A equipe identificou um contato incorreto; exige motivo. |
| 👎 Não utilizar | Restrição explícita de uso; exige motivo. |
| Registrar tentativa | Guarda uma tentativa sem alterar a avaliação vigente. |
| Reavaliar com motivo | Reabre um contato antes marcado como errado/não utilizar. |
| Nota | Acrescenta uma observação sem mudar a situação. |

Cada registro guarda o perfil responsável, a data do contato, a data de gravação, uma referência opcional do acordo e a observação. A avaliação em destaque é a mais recente registrada, não uma votação por maioria. Cada pessoa tem uma avaliação atual por contato; o histórico das anteriores continua disponível. A tela exibe os últimos 50 registros humanos e permite paginar o histórico B2.

O WhatsApp abre somente para formato brasileiro compatível e contato não bloqueado. Não envia mensagens. Em “Sem retorno”, há um aviso antes de abrir; em “Número errado” ou “Não utilizar”, a abertura fica desabilitada até reavaliação com motivo.

Encerramentos automáticos por inatividade permanecem no histórico e nunca viram avaliações negativas automaticamente. Nenhum contato foi telefonado, consultado no WhatsApp ou marcado como confirmado na preparação desta entrega.

## 6. Janela rápida e fixação

- **Janela rápida:** abre uma janela menor da própria web, com busca e avaliações.
- **Fixar acima:** usa Document Picture-in-Picture quando disponível em navegador compatível, com HTTPS e clique do usuário. A janela pode ficar sobre outros aplicativos; precisa manter sua aba de origem aberta, sem navegar para outra página.
- Se o navegador não suportar a API, a aplicação informa a limitação. Uma janela comum não pode ser mantida acima de todos os programas por um site em qualquer navegador.
- Dentro da versão compacta o conteúdo é o mesmo, ligado ao mesmo banco e à mesma sessão.

A compatibilidade real com o gerenciador de janelas do seu computador depende do navegador. Foi testada a abertura da janela convencional e o layout compacto; o comportamento de sobreposição no seu Windows deve ser conferido no navegador que a equipe utiliza.

Referências: https://developer.chrome.com/docs/web-platform/document-picture-in-picture e https://developer.mozilla.org/en-US/docs/Web/API/DocumentPictureInPicture/requestWindow

## 7. Atualização compartilhada e acesso futuro

Os dados ficam no servidor, não no armazenamento local de cada computador. A agenda consulta revisões a cada cinco segundos quando ativa e comunica alterações às outras janelas do mesmo navegador. O navegador pode reduzir a frequência em segundo plano. Formulários abertos não são substituídos durante a digitação: a atualização é aplicada quando fecham.

Se houver falha de rede, a tela informa o erro e não confirma uma gravação que não teve resposta. Antes de repetir, atualize para conferir. Sessão expirada exige nova entrada. A agenda exige autorização novamente em cada requisição.

**Somente para uma futura liberação deliberada:** `AGENDA_NAC_ACCESS=nac` permite que os integrantes atuais do roster do NAC consultem e avaliem. Importar, cadastrar, editar e vincular continuam exclusivos do admin NAC. Não ative essa opção neste primeiro momento. Ela não concede permissões administrativas nem cria novos integrantes.

O autor das avaliações é o perfil conectado na Central. O mecanismo de login existente não foi alterado: se a instalação identifica perfis apenas pelo email digitado, isso não passa a ser uma identidade verificada pela Microsoft com esta atualização.

## 8. Conferência e reversão

Foram executados 35 testes automatizados, incluindo importação, concorrência, idempotência, acesso administrativo e regressões dos outros módulos; também foram feitos testes de navegador e importação integral da base real em banco isolado. PostgreSQL de produção e sobreposição nativa no Windows não foram acessados/testados.

Para rodar a suíte em uma cópia local da Central completa:

```sh
python -m unittest discover -s validacao_agenda_nac -v
```

A suíte usa banco temporário, sem `DATABASE_URL` de produção. A conferência do arquivo real foi separada e não faz parte do ZIP para evitar distribuir seus contatos.

Para desfazer a integração, restaure apenas a versão anterior de `pops_entry.py` pelo histórico do GitHub e faça novo deploy. As tabelas da agenda podem permanecer no banco sem interferir nos módulos anteriores. Não apague tabelas nem altere permissões para reverter a interface.
