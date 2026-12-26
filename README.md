# Central de Iniciativas CJ · versão revisada

Espaço de trabalho da Controladoria Jurídica da Queiroz Cavalcanti Advocacia. Reúne iniciativas, resultados, NAC e campanhas, POPs, férias, lugares da sala, perfil e os módulos de pessoas autorizados pelas regras existentes.

## Atualizar a versão hospedada

Siga **ATUALIZAR_CENTRAL_REVISADA.md**. O pacote de atualização mantém a estrutura de pastas do repositório. A entrada que reúne todos os módulos é:

```text
gunicorn pops_entry:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120 --limit-request-line 4094
```

O comando de build continua `pip install -r requirements.txt`. Não troque DATABASE_URL, a senha, os tokens do executor nem as outras variáveis já configuradas. O banco compartilhado continua sendo o existente; os arquivos de exemplo não substituem a base do Neon durante esta atualização.

## Uso diário

Use o menu lateral para trocar de módulo. Em telas menores, abra o menu pelo botão no alto. A busca “Ir para um módulo”, também disponível por Ctrl+K, encontra as áreas da Central. RAI, IGP e IQN ficam dentro de Resultados CJ; o mutirão GOL fica dentro do NAC. Pessoas/datas e IQN continuam seguindo as restrições atuais de acesso.

As férias estão disponíveis em `/ferias`, com os mesmos filtros, vínculos com perfil, solicitações e aprovações. O perfil segue em `/central#perfil`. O botão Sair encerra a sessão pelo mecanismo existente.

A administração continua no botão Administrar, no rodapé da Central, visível somente conforme as regras atuais. Ter permissão para administrar não abre a visão administrativa automaticamente: a primeira entrada permanece na visão do time.

## Revisão e limites

Leia **RELATORIO_REVISAO_CENTRAL.md** para o que mudou, o que foi verificado e as pendências. Os arquivos de autorização, identidade, aprovação e regras do ADM foram preservados. O manifesto **MANIFESTO_REVISAO.json** relaciona arquivos e hashes SHA-256.

O modo `ACCESS_MODE=profile` identifica o perfil pelo email cadastrado; ele não autentica a conta Microsoft. A revisão mantém esse comportamento existente. SSO Microsoft real exige a configuração correspondente; não foi ativado por este pacote.

O pacote recebido não continha a implementação completa do GLPI. A ausência passa a ter uma resposta explicativa, sem simular execução. Lexio continua dependendo do executor e da conta configurados no computador anfitrião. O Excel continua sendo processado no navegador em lotes de até três arquivos; arquivos grandes dependem dos recursos do computador e do carregamento do motor WebAssembly.

## Configuração do robô

A configuração local `robo/config.json` contém token e não faz parte destes ZIPs. Preserve o arquivo que já funciona no computador anfitrião. O exemplo sem segredos é `robo/config.example.json`; a configuração pode ser feita pelos scripts originais. A atualização visual não exige reconfigurar o executor.

`.gitignore` passa a excluir configuração local, segredos, ambientes Python e bancos locais. Isso não remove um arquivo que já tenha sido versionado. Se o token já foi exposto publicamente, substitua-o no Render e no computador do executor de forma coordenada.

## Testes locais

```text
python -m unittest discover -s tests -v
```

A suíte usa um diretório temporário, perfis de teste e uma senha gerada para o teste. Não conecta ao Neon, não usa DATABASE_URL do ambiente, não roda o robô e não altera a produção. Instale previamente as dependências de `requirements.txt` em ambiente de desenvolvimento.

Os guias anteriores permanecem como histórico das etapas do projeto. Para esta versão, priorize as instruções de atualização e o relatório acima. GitHub Pages permanece desativado; esta aplicação precisa do backend para as funções compartilhadas.
