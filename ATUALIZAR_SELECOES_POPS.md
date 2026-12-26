# Seleção visual de pessoas nos POPs

## Como instalar

1. Extraia o ZIP.
2. No repositório GitHub da Central, abra a pasta existente `pops`.
3. Substitua, dentro dela, os dois arquivos: `app.js` e `style.css`.
4. Faça o commit e aguarde o deploy do Render. Se o deploy automático estiver desligado, use Manual Deploy > Deploy latest commit.
5. Atualize a página dos POPs com Ctrl+F5.

Caminhos finais:

- `pops/app.js`
- `pops/style.css`

Não coloque esses arquivos na raiz e não substitua nenhum `index.html`. Mantenha os arquivos Python, o banco de dados, as variáveis e o Start Command existentes. Este pacote é uma atualização da versão já instalada dos POPs com fluxos e registro de acessos.

## O que mudou

As listas antigas que exigiam Ctrl/Cmd foram substituídas por caixas visuais para selecionar pessoas em:

- Quem pode editar os POPs de cada núcleo.
- Quem pode revisar e aprovar os POPs de cada núcleo.
- Quem deve confirmar a leitura de cada POP.

Cada grupo tem busca local por nome ou email, caixas marcadas em destaque, contador e resumo dos selecionados. A busca não apaga as marcações fora do filtro. O filtro Só selecionados mostra apenas quem já está marcado. Marcar resultados adiciona somente as pessoas visíveis na busca, mantendo as outras marcações. Limpar seleção desmarca todo o grupo, inclusive pessoas fora da busca atual.

O responsável pelo procedimento também ganhou cartões de seleção. Nesse caso, os botões são de escolha única: somente uma pessoa pode ser responsável. O público obrigatório usa duas opções explícitas: pessoas selecionadas ou todos os integrantes ativos.

## Como salvar

Na gestão dos núcleos, clique em Salvar núcleo para aplicar as mudanças de edição e aprovação daquele núcleo. Cada núcleo tem suas próprias seleções.

No rascunho do POP, use Salvar agora ou o salvamento automático existente. As regras de leitura obrigatória seguem o fluxo normal de revisão e publicação da versão. Buscar ou filtrar pessoas não salva alterações nem modifica a seleção.

As permissões cadastradas anteriormente são carregadas com as caixas correspondentes marcadas; a instalação não altera o banco nem concede permissões. Edição, aprovação, responsabilidade pelo conteúdo e leitura obrigatória são configurações independentes. A validação de permissões e as restrições de aprovação continuam sendo realizadas pelo servidor.

Se uma seleção salva não estiver no cadastro ativo retornado pela Central, ela é identificada como Fora do cadastro ativo e preservada visualmente para conferência. As validações existentes do servidor continuam valendo ao salvar.

O relatório de acessos exclusivo do admin, a exclusão administrativa, os fluxos interativos e os outros módulos permanecem com os recursos da versão anterior.

## Validação

Testado localmente em navegador, com dados isolados: preservação das marcações, busca, filtro de selecionados, inclusão e remoção em lote, escolha única do responsável, salvamento manual e automático, reabertura, separação das permissões de edição/aprovação, leitura para selecionados/todos e layout em computador e celular. Nenhum usuário ou dado de teste faz parte deste pacote. A atualização não foi aplicada em produção.
