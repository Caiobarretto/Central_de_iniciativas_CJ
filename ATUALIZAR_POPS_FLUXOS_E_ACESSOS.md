# Atualização dos POPs — fluxos, navegação e acessos

## Arquivos para o GitHub

Extraia o ZIP. Atualize os arquivos mantendo exatamente estas pastas:

| Local no repositório | Arquivo |
| --- | --- |
| Raiz, junto de server.py | pops_store.py |
| Raiz, junto de server.py | pops_addon.py |
| Dentro da pasta pops | app.js |
| Dentro da pasta pops | style.css |

Não substitua nenhum index.html. Este pacote não contém index.html. Não coloque app.js e style.css na raiz: abra a pasta pops no GitHub antes de enviar esses dois arquivos.

Mantenha os demais arquivos da Central, o banco, requirements.txt, as variáveis do Render e o Start Command existente com pops_entry:application. Esta é uma atualização do módulo POPs já instalado, não um pacote completo da Central.

Faça o commit. Aguarde o deploy no Render; se o deploy automático estiver desligado, use Manual Deploy > Deploy latest commit. Depois recarregue a página dos POPs com Ctrl+F5.

## Consulta mais visual

O leitor passa a ter Visão do fluxo, Passo a passo e Documento completo. Os cartões abrem diretamente cada etapa; os botões Anterior e Próxima facilitam a consulta. Conferir uma etapa salva o progresso sem registrar automaticamente ciência de leitura.

A busca continua pesquisando o documento completo. O texto, as imagens e as regras do procedimento são preservados. Prazos são destacados somente quando estão explicitamente presentes no texto, sem criar novos prazos.

Na edição de um rascunho, Botões de acesso rápido permite cadastrar os endereços reais de sistemas e materiais. Salve e siga a revisão/publicação normal para disponibilizá-los. Nenhum endereço de sistema foi presumido ou inserido por este pacote.

## Leitura obrigatória e consulta livre

A contagem de acessos funciona independentemente da leitura obrigatória. No rascunho, o responsável pode deixar a leitura opcional ou exigir ciência apenas dos integrantes selecionados ou de todos. Outros integrantes continuam podendo consultar os procedimentos publicados, conforme as regras existentes do módulo.

Novos rascunhos começam com leitura opcional. As configurações dos POPs já publicados são preservadas. Para mudar a obrigatoriedade de um POP existente, edite, revise e publique uma nova versão.

## Relatório exclusivo do admin

Entre no modo administrativo existente da Central com a permissão POPs. Abra um procedimento e clique em Acessos ao POP.

O relatório mostra o total de aberturas, quantidade de pessoas, nome e email de cada pessoa, quantidade individual, primeiro e último acesso, gráfico dos dias de acesso e exportação CSV. Editores, revisores e leitores sem acesso administrativo não podem consultar esse relatório, inclusive pela API. Ter atribuição de revisão por núcleo não concede acesso ao relatório.

A identidade usada é a da sessão atual da Central. Este módulo reutiliza a autenticação existente e não acrescenta outra verificação de identidade.

A contagem começa depois da instalação desta atualização. Não é possível reconstruir aberturas anteriores que não foram registradas.

Cada entrada no POP conta uma abertura, inclusive recarregar a página ou voltar à biblioteca e reabrir. Navegar entre etapas, mudar o modo de leitura, pesquisar, passar o mouse no cartão, pré-carregar conteúdo ou atualizar dados em segundo plano não acrescenta aberturas. Prévias de rascunhos e versões restritas abertas por pessoas autorizadas também contam; o relatório informa essa regra. Acesso não significa leitura concluída, aprovação nem tempo de leitura.

Os dados são salvos no banco compartilhado existente. A tabela adicional é criada automaticamente pelo módulo. A exclusão definitiva de um POP, disponível apenas ao admin, também remove seus registros de acesso; mantém-se o controle existente que impede o POP inicial de reaparecer.

## Navegação e preservação dos módulos

Biblioteca e Minhas leituras reaproveitam o catálogo já carregado; a seleção da aba responde imediatamente. O módulo antecipa detalhes ao focar ou apontar um cartão e evita pedidos repetidos simultâneos. Os dados são revalidados periodicamente e após alterações. O cache é temporário, apenas na memória da página, associado ao perfil; não usa armazenamento público compartilhado. O botão Atualizar permite consultar o servidor imediatamente.

Carregamentos reais mostram animações. Hospedagem, rede e consultas ainda podem causar espera; não há promessa de eliminar a latência do Render.

Este pacote altera somente as quatro peças do módulo POPs listadas acima. Mantém os fluxos existentes de criação, revisão, publicação, ciência, anexos, exclusão administrativa e encaminhamento para os outros módulos da Central.

## Validação realizada

Foram aprovados 17 testes locais de regressão, permissões, registro de acessos, deduplicação, validação de links e exclusão. Também houve teste em navegador de leitura guiada, busca, versão móvel, edição e troca de abas com atraso de API simulado. A biblioteca e as leituras trocaram sem uma nova consulta quando o catálogo estava carregado.

Os testes usaram banco e usuários isolados, não dados de produção. O pacote não contém banco, credenciais nem usuários de teste. O deploy em produção deve ser feito pelo GitHub/Render conforme as instruções acima.
