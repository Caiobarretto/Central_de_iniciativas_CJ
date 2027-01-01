# Atualização da Central CJ — mutirão geral e navegação

Preparada em 01/01/2027 sobre a versão consultada do repositório (`9888bca`), que já contém a Agenda NAC. Pacote incremental: precisa ser aplicado à Central existente. Não é um site independente e não foi publicado no seu Render.

## Instalação no GitHub

1. Extraia o ZIP.
2. No repositório `Central_de_iniciativas_CJ`, envie **todos os arquivos e pastas extraídos**, preservando os caminhos. Substitua os arquivos de mesmo nome. Não envie apenas o ZIP e não coloque tudo dentro de uma pasta extra.
3. Não exclua os arquivos antigos da Central. Os demais módulos e os documentos anteriores continuam sendo utilizados.
4. Aguarde o deploy do Render. Não há alteração de dependências, senha, permissões ou variáveis de ambiente.
5. Abra a Central e atualize com **Ctrl + F5** para receber a nova interface.

O comando de início da Central com POPs permanece:

```sh
gunicorn pops_entry:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
```

Mantenha sua `DATABASE_URL` atual. A tabela adicional de configuração do mutirão é criada automaticamente, sem apagar tabelas existentes.

## Arquivos da atualização

| Local | Arquivos |
| --- | --- |
| Raiz | `nac_entry.py`, `nac_addon.py`, `nac_campaign.py`, `nac_report.py`, `nac_contacts.py`, `pops_store.py`, `workspace_ui.py` |
| `nac/` | `painel.html`, `mutirao.html`, `mutirao.css`, `mutirao.js`, `gol_campaign.json` |
| `agenda_nac/` | `app.js`, `style.css` |
| `cj/` | `loading.js` |
| `cj/ui/` | `workspace.js`, `workspace.css`, `activity.js` |
| `validacao_central_2027/` | Suíte opcional de testes locais |

Os arquivos de autorização (`admin_access.py`, `module_permissions.py`, `access_auth.py`, `profile_auth.py`, `sso_auth.py`, `users_directory.py`, `server.py`) não foram alterados e não fazem parte da atualização.

## O que mudou

### Painel de Mutirão

Dentro do **Painel NAC**, o botão passa a abrir **Painel de Mutirão**, com visual geral em azul e roxo, ilustração animada de colaboração e sem a identidade exclusiva da GOL.

- Novo endereço: `/nac/mutirao`.
- O endereço antigo `/nac/gol` também abre o painel geral; os links antigos continuam utilizáveis.
- Aceita acordos de todos os clientes, com a data real do fechamento, inclusive datas anteriores, até hoje.
- Cliente é obrigatório no formulário do mutirão.
- Mantém ranking, registro de acordos, dashboard, fechamento e reabertura dos registros.
- Os participantes e as permissões de cadastro continuam os mesmos. A atualização não inclui nem remove integrantes.
- O histórico da campanha GOL foi preservado. Os documentos específicos continuam em **Materiais específicos da GOL · histórico**, identificados para não serem confundidos com orientações gerais.
- A meta inicial herda a meta anterior. O admin NAC pode alterá-la em **Definir meta**, sem modificar as metas mensais do NAC.

**Importação:** envie o relatório completo dos meses que deseja atualizar **dentro deste mutirão**. Todos os clientes do arquivo são aceitos. Somente os meses presentes no arquivo são substituídos no mutirão; outros meses e os acordos do NAC fora desse recorte são preservados. A prévia informa o que será atualizado. Arquivos inválidos não são confirmados.

Se o caso já estiver no NAC com o mesmo identificador e mês, ele será vinculado ao mutirão, sem criar uma segunda contagem. Uma duplicidade ambígua deve ser corrigida antes da importação. O vínculo do mutirão é mantido quando a atualização mensal do NAC contém novamente o mesmo caso. Continua valendo a regra do importador mensal: casos ausentes do relatório completo do mês deixam a base ativa daquele mês. As cópias de segurança existentes continuam sendo criadas antes da substituição.

O identificador interno antigo foi mantido para reconhecer os registros já salvos. Não edite esse identificador no JSON para mudar o título ou criar outra campanha.

### Agenda de contatos

- Os números aparecem em tamanho menor abaixo do nome. Em cadastros com muitos contatos, há uma prévia de até quatro números e a indicação da quantidade restante; a ficha mostra todos.
- **Sem retorno**, **Número errado** e **Não utilizar** ganham cartão vermelho e 👎 explícito.
- O número afetado também fica vermelho dentro da ficha.
- Quando há vários números, cada um mantém sua própria situação. O aviso vermelho do cadastro não invalida os demais contatos automaticamente.
- Nenhuma avaliação foi criada automaticamente nem alterada a partir da planilha.
- A agenda continua com o acesso administrativo já configurado.

### Navegação lateral

No computador, a barra fica recolhida com os ícones. Passar o mouse ou navegar pelo teclado expande os nomes, com animação e ajuste do espaço do conteúdo. No celular, o botão de menu continua abrindo a navegação. As opções exibidas seguem as permissões atuais.

### Foto no cabeçalho

A foto cadastrada em Meu Perfil aparece no cabeçalho dos módulos. Alterações feitas no próprio perfil atualizam o cabeçalho e comunicam as outras janelas do navegador. Ao voltar à janela ou na verificação periódica, a foto é conferida novamente. Sem foto, ou se ela não carregar, permanecem as iniciais.

### Modo apresentação

Os botões existentes no NAC, mutirão e Resultados CJ usam o mesmo comportamento. A navegação lateral e o cabeçalho deixam de ocupar espaço. Um botão **Sair da apresentação** permanece visível; **Esc** também sai. Quando o navegador permite, o modo usa tela cheia; se não permitir, o layout de apresentação continua funcionando na aba.

### Carregamento e avisos

As trocas de módulo e as consultas solicitadas pelo usuário usam uma camada de carregamento em tela inteira, com fundo translúcido, animação e mensagem. Ela também cobre os formulários dos POPs e do NAC enquanto a operação aguarda resposta.

- Salvar, enviar para revisão, publicar, importar e outras gravações mostram andamento e confirmação ou falha.
- Falhas de conexão, validação e pendências retornadas pelo servidor aparecem em um aviso visível com botão de fechar.
- Não há repetição automática de gravações. Se a conexão cair antes da confirmação, atualize para conferir o resultado antes de repetir.
- As consultas automáticas de atualização não bloqueiam a tela a cada intervalo.
- O salvamento automático dos POPs permanece discreto para não interromper a digitação. O botão **Salvar agora** mostra o carregamento completo; falhas de salvamento continuam explícitas.
- Ferramentas da mesma origem abertas em iframe compartilham o acompanhamento das chamadas web após a inicialização. Conteúdo externo, como páginas Microsoft, mantém o comportamento e as limitações do próprio provedor.

### Publicação dos POPs

A **conclusão escrita é opcional para aprovar e publicar**, inclusive na exceção confirmada pelo admin principal. As caixas de conferência continuam necessárias. Permanecem as permissões de edição/revisão e a regra de que somente o admin principal pode confirmar a exceção para aprovar a própria versão. Os motivos de devolução, exclusão e arquivamento continuam obrigatórios, pois são ações diferentes da publicação.

## Conferência realizada

- 46 testes automatizados de funcionalidades e regressão passaram em banco temporário.
- Testes no navegador passaram com navegação, menu recolhido/expandido, apresentação, carregamento sobre formulário, registro de outro cliente, meta do mutirão, foto no cabeçalho, contato vermelho, salvamento, envio para revisão, publicação sem conclusão escrita, aviso de falha e visual de celular.
- Não foram registrados acordos, enviados POPs ou alteradas fotos no banco de produção. Os registros utilizados no navegador foram sintéticos.

Para rodar a suíte em uma cópia local completa da Central:

```sh
python -m unittest discover -s validacao_central_2027 -v
```

A suíte configura um banco temporário e não utiliza a conexão PostgreSQL de produção.

## Reversão

Se precisar voltar à interface anterior, restaure pelo histórico do GitHub os arquivos substituídos e faça novo deploy. A tabela adicional do mutirão pode permanecer no banco. Não é necessário apagar dados nem modificar a lista de admins para reverter a interface.
