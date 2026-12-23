# Exclusão de POPs — somente admin

Atualização do módulo POPs e Conhecimento já instalado. Acrescenta o botão **Excluir POP** ao abrir um procedimento, visível somente para um admin com permissão `pops` e sessão administrativa ativa.

## Enviar ao GitHub em dois locais

1. Na **raiz** do repositório, onde está `pops_entry.py`, substitua somente **`pops_store.py`** pelo deste pacote.
2. No GitHub, entre na pasta **`pops`**. Dentro dela, substitua somente **`app.js`** pelo arquivo que está em `pops/app.js` neste pacote.
3. Faça deploy do último commit no Render e atualize a página com Ctrl + F5.

**Não substitua nenhum index.html. Não altere o Start Command, o banco ou os arquivos de outros módulos.** Mantenha a entrada atual `pops_entry:application` e as opções já utilizadas do Gunicorn. Não envie o app.js de POPs à raiz do repositório.

## Usar a exclusão

1. Entre em **Administrar** na Central com a senha administrativa existente.
2. Abra **POPs e Conhecimento** e consulte o procedimento que deseja excluir. Rascunhos e arquivados ficam em **Gestão e revisão**.
3. Clique em **Excluir POP**.
4. Informe o motivo, digite exatamente **EXCLUIR** e marque a confirmação do alcance da exclusão.
5. Clique em **Excluir definitivamente**.

A exclusão retira todas as versões e rascunhos do procedimento, seus anexos, ciências de leitura e progresso. A Central não oferece desfazer essa operação. O botão Arquivar continua funcionando como antes.

Editores e revisores designados por núcleo não ganham o direito de excluir. Além de ocultar o botão, a API verifica a permissão administrativa, a sessão com senha, o token de proteção da requisição, a confirmação e a revisão atual do POP.

## Preservação e registro

- A atualização não exclui nada ao ser instalada. A exclusão só acontece quando o admin conclui a confirmação na tela.
- As consultas e exclusões no banco são limitadas ao identificador do POP escolhido. Outros procedimentos e módulos permanecem preservados.
- Fica um registro administrativo resumido com título, autor da exclusão, motivo, data e quantidade de versões removidas. O conteúdo dos documentos não fica nesse registro.
- A nova tabela `cj_pops_deletions` é criada automaticamente. Não execute scripts manuais nem limpe o banco.
- Se o POP inicial da Coordenação for excluído, o registro impede que a importação automática o recrie em um futuro deploy.
- O DOCX original incluído no pacote de instalação continua sendo um arquivo do repositório. Excluir o POP apaga as cópias e os dados dele no banco; não altera o histórico Git, backups externos ou arquivos já baixados.

## Validação

Verificado localmente: bloqueio para não administradores; exigência de sessão, confirmação e motivo; conflito entre alterações; exclusão de versões, anexos e leituras do POP escolhido; preservação de outro POP; registro administrativo e ausência de recriação no reinício. Também foi testado o fluxo pelo navegador. Nenhum POP da hospedagem real foi excluído por esta conversa.
