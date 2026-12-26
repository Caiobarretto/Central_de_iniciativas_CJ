# Atualização da Central revisada

## 1. Antes de enviar

Esta atualização usa o projeto completo enviado em 26/12/2026 como referência. Não há acesso ao banco do Render/Neon neste ambiente. Os dados operacionais atuais continuam no banco compartilhado existente.

No repositório do GitHub, salve uma cópia da versão atual ou anote o commit atual para poder reverter o código. Não apague o repositório, o banco nem os outros módulos.

Há dois ZIPs: o de atualização contém somente arquivos alterados/adicionados e é o recomendado para atualizar o repositório existente; o completo contém o projeto revisado para arquivo ou uma instalação completa, sem a configuração privada do computador do robô.

## 2. Enviar para o GitHub

1. Extraia o ZIP de atualização.
2. Envie os arquivos para as mesmas posições no repositório. Os arquivos que estão na raiz do ZIP ficam na raiz do projeto; as pastas `cj`, `nac`, `robo` e `tests` mantêm seus nomes e estrutura.
3. Não crie uma pasta adicional envolvendo o projeto dentro do repositório.
4. Confira o resumo das alterações no GitHub. A lista de referência está no manifesto. Nesta revisão, o `index.html` da raiz foi efetivamente revisado e deve ser atualizado junto com o restante do pacote.
5. Faça o commit. Não envie apenas o `index.html`: a navegação comum também depende de `workspace_ui.py`, dos arquivos em `cj/ui`, de `cj/ferias.html` e da atualização de `pops_entry.py`.

Não há substituição dos arquivos de permissões do ADM no ZIP de atualização. O pacote completo conserva esses arquivos byte a byte em relação ao material enviado.

## 3. Conferir o Render

O build continua:

```text
pip install -r requirements.txt
```

A entrada que mantém Central, NAC, POPs e Lugares funcionando juntos é:

```text
gunicorn pops_entry:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120 --limit-request-line 4094
```

Se o serviço já usa `pops_entry:application`, mantenha-o. Se ainda aponta para `server:application`, atualize o campo Start Command para o comando acima. O arquivo `render.yaml` foi corrigido, mas um serviço criado manualmente pode continuar usando o comando salvo no painel do Render.

Mantenha as variáveis de ambiente já configuradas, especialmente DATABASE_URL, ADMIN_USER, ADMIN_PASSWORD, PUBLIC_URL, ACCESS_MODE e as do robô. Não reinicialize o banco, não troque sua URL e não substitua a senha administrativa para aplicar uma mudança visual.

Aguarde o deploy automático ou execute Manual Deploy > Deploy latest commit. Não é necessário mudar o computador anfitrião da Lexio para aplicar esta revisão.

## 4. Conferir após o deploy

- Abra a Central e pressione Ctrl+F5. A primeira entrada deve continuar na visão do time.
- Troque entre Iniciativas, Resultados CJ, NAC, POPs, Férias, Lugares e Meu perfil pelo menu. Em um celular, teste o botão de menu.
- Teste a busca rápida no alto ou por Ctrl+K. RAI, IGP e IQN ficam conectados aos Resultados CJ; a campanha GOL continua dentro do NAC.
- No perfil, teste o detalhamento da RAI e confira se o integrante e o mês do link foram preservados.
- Confira o botão Administrar com os perfis autorizados e a senha administrativa atual. Um integrante sem permissão não deve ganhar controles administrativos.
- Abra as férias e confira os períodos reais e as solicitações. Só a liderança atual deve conseguir decidir sobre seus liderados, conforme as regras existentes.
- Confira os relatórios mensais reais, as fotos, os materiais e o estado do robô anfitrião. A revisão local não executou o robô na conta Lexio nem acessou o SharePoint/Power BI do escritório.
- Teste Sair. Ao tentar reabrir uma área autenticada, a página deve pedir a entrada novamente.

As fontes e configurações iniciais do projeto são conservadas. A atualização não recria cadastros excluídos nem importa de novo a base do NAC/RAI. Nas páginas, os dados ao vivo continuam vindo das APIs com as regras existentes.

## 5. Pendências identificadas

**GLPI:** o ZIP recebido não contém a fila e o executor originais completos. O sistema passa a informar a instalação incompleta em vez de gerar erro de importação. Para funcionar, ainda é necessário integrar os arquivos reais desse robô. Caso você os tenha em outro pacote, preserve a implementação original; esta revisão não fornece uma simulação de GLPI.

**Token do robô:** `robo/config.json` continha token configurado e foi excluído dos ZIPs de entrega. Preserve o arquivo local que já está funcionando. `.gitignore` não remove arquivos anteriormente rastreados pelo Git. Se esse token foi exposto, troque o valor de forma coordenada no Render e no computador anfitrião. Nenhuma troca foi feita nesta revisão.

**Login atual:** o modo profile é seleção por email, sem prova de titularidade da conta Microsoft. Não foi convertido em SSO e as regras do ADM foram mantidas.

## 6. Reverter o código, se necessário

Use o commit anterior no GitHub/Render para restaurar o código. Esta revisão não exige exclusão ou recriação de tabelas, nem mudança de credenciais. Não remova dados do Neon para desfazer uma atualização visual.
