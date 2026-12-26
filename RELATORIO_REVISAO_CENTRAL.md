# Revisão da Central de Iniciativas CJ

Referência: projeto completo enviado em 26/12/2026. Objetivo: facilitar o uso diário de aproximadamente 30 colaboradores, com navegação consistente, informação legível e vínculo entre rotina, conhecimento e resultados.

## Resultado da revisão

A Central passa a ter uma estrutura comum entre os módulos: menu lateral, cabeçalho compacto, indicação da área atual, perfil, saída e navegação rápida. Em celular, o menu vira uma gaveta acessível pelo botão no alto. As telas preservam seus componentes funcionais e as particularidades necessárias, como a identidade laranja da campanha GOL e os destaques vermelhos das iniciativas.

As permissões do ADM foram preservadas. Os arquivos originais de autorização, autenticação, diretório, escopo das equipes e aprovação de férias não foram alterados. O manifesto permite conferir essa preservação por hash. A nova camada de apresentação não concede administração, não cria outro cadastro de permissões e não elimina a senha do ADM.

## Mudanças realizadas

| Área | Ajuste | Efeito no uso diário |
| --- | --- | --- |
| Navegação | Menu comum entre Central, Resultados CJ, NAC, POPs, férias, lugares, pessoas autorizadas e perfil | Trocar de área sem voltar à página inicial |
| Localização | Título, item ativo e indicação da área atual | Saber em qual módulo está, inclusive no perfil e nos submódulos da RAI/IGP/IQN |
| Busca de módulos | Busca por nome e assunto, com Ctrl+K e teclado | Ir diretamente a RAI, férias ou POPs sem procurar botões espalhados |
| Visual | Espaçamentos, fontes, botões, bordas, cabeçalho e rodapé padronizados | Uma experiência coerente entre módulos construídos em momentos diferentes |
| Celular | Menu recolhível, filtros ajustados e cartões em uma coluna quando necessário | Consultar a Central em telas menores sem perder funções |
| Férias | Nova rota `/ferias`, reutilizando o calendário e a aprovação atuais | Consultar e navegar pelo calendário como uma área da Central |
| Perfil | Remoção do destaque de iniciativas nessa visualização e iniciais coerentes com primeiro/último nome | Foco nos dados pessoais, férias e resumo RAI |
| Perfil → RAI | Correção dos parâmetros descartados ao entrar na RAI | O detalhamento mantém integrante e mês do link |
| Resultados | Troca de submódulo preserva os demais parâmetros da URL | Menos perda de contexto ao alternar as visões |
| Iniciativas | Remoção dos cards renderizados salvos no HTML, de um iframe antigo de modal e de efeitos residuais | Conteúdo inicial vem do servidor; não carrega uma ferramenta antiga escondida |
| Dados estáticos | Retirada do perfil pessoal salvo no HTML e da lista de férias embutida nas páginas | Os dados exibidos seguem as APIs e seus escopos, sem referência estática paralela |
| Calculadora | Retirada dos antigos volumes de exemplo já preenchidos | O usuário informa os dados do período; a fórmula foi preservada |
| Navegação/carregamento | Feedback imediato ao seguir os atalhos, consultas GET com limite de espera e coalescência de algumas consultas idênticas | Menos aparência de botão sem resposta e menos consultas duplicadas |
| Central | Reuso de consultas simultâneas de catálogo/sessão | Evita repetir a mesma atualização em paralelo |
| Servidor | Cache apenas de transformações estáticas de HTML e cache com versão para CSS/JS comuns | Evita refazer trabalho que não depende do usuário, sem compartilhar respostas pessoais |
| NAC | Proteção contra pintar um mês antigo enquanto outro já foi escolhido | Menos troca transitória de dados ao avançar/voltar rapidamente |
| Entrada Render | `render.yaml` passa a usar `pops_entry:application` | A configuração declarada passa a reunir a cadeia completa de módulos |
| Credenciais | Correção de favicon apontando para caminho do Windows | Remove uma referência que só existia na máquina de origem |
| Login/credenciais | Refinamentos de fonte, cor, foco e movimento reduzido | Coerência com a identidade da Central, mantendo o fluxo atual |
| Exportação | Remoção da nova camada dependente do servidor na cópia HTML exportada | O exportador existente não leva uma navegação quebrada por recursos `/ui` locais |
| GLPI incompleto | Resposta estruturada e explicativa se a implementação original não está instalada | Evita erro interno causado por módulo inexistente, sem fingir executar o robô |
| Configuração local | Segredo do computador do robô fora dos ZIPs; exemplo sem token e `.gitignore` | Evita reenviar a configuração privada na atualização |

## Permissões e regras mantidas

- A primeira entrada continua na visão do time. Administrar continua no rodapé da Central e usa as condições e a senha já existentes.
- O administrador principal mantém os direitos atuais. A delegação por módulo continua usando as regras anteriores.
- Um administrador de um módulo não ganha acesso de edição aos outros por causa do menu comum.
- Pessoas/datas e IQN continuam disponíveis apenas aos perfis admitidos pelas regras anteriores.
- A RAI mantém os escopos individual, liderança/equipe e administração. A camada visual não recalcula GRD nem modifica metas.
- A liderança continua responsável por decidir as solicitações de férias dos seus liderados atuais. As APIs de aprovação não foram modificadas.
- POPs mantêm edição, revisão, publicação, leitor interativo, caixinhas de pessoas, leitura obrigatória configurável e exclusão administrativa. A contagem de acessos permanece separada da ciência de leitura e consultável apenas pelo admin.
- NAC mantém importação administrativa, substituição dos meses presentes no arquivo, cópias de segurança, autoria histórica, metas e regras de registro. A campanha GOL continua separada no NAC.
- O processamento do Excel, a fila e o executor Lexio conservam os códigos operacionais recebidos. Nenhum arquivo de relatório, acordo ou configuração real foi enviado a um serviço externo durante os testes.

## Verificações executadas

A suíte incluída no projeto tem **16 testes automatizados de backend**, executados com sucesso em banco SQLite temporário. Usa senha gerada para testes e perfis isolados; não conecta ao Neon.

| Verificação | Resultado observado |
| --- | --- |
| Rotas sem sessão | Áreas autenticadas redirecionam ou retornam 401 conforme o comportamento existente |
| ADM principal | Senha continua necessária; controles originais abrem após a entrada administrativa |
| Integrante comum | Sem acesso às APIs administrativas e às informações de acesso dos POPs |
| ADM delegado | Restrição ao módulo concedido mantida; sessão administrativa de outra identidade não é reutilizada |
| Liderança | RAI limitada à própria liderança e equipe; férias respeitam o escopo existente |
| Origem e CSRF | Escritas sem token ou com origem divergente são negadas |
| POPs | Registro de acesso deduplicado sem gerar ciência de leitura |
| Importação NAC | Substituir dezembro preserva janeiro; autoria histórica é mantida; arquivo inválido não altera quantidade nem revisão |
| Férias | Proposta fica pendente; integrante sem atribuição não aprova; liderança atual aprova; repetição com versão antiga é recusada |
| Excel | Motor recebido processou um XLSX sintético pequeno, normalizou segmentos, distinguiu Vida de Movida, gerou resumo e preservou outra aba |
| Concorrência local | 30 consultas autenticadas de leitura, com até 10 threads simultâneas, responderam 200 no ambiente isolado |
| Saída | Sessões de perfil e administrativa são encerradas; a área protegida volta a exigir entrada |
| Assets | CSS/JS têm versão, ETag e resposta 304; caminhos arbitrários não são publicados |
| Referências estáticas | Páginas não levam mais a lista embutida de férias como uma base paralela |

Também foram executadas verificações sintáticas de todos os arquivos Python, JavaScript e scripts ativos dos HTMLs, sem erros. A navegação automatizada em navegador passou por Central, POPs, Lugares, NAC, GOL, Resultados CJ, RAI, IGP, Pessoas, Férias e Perfil em computador e celular, sem erro JavaScript ou resposta 500 nesse percurso e sem transbordamento horizontal da página nos tamanhos verificados.

O teste de interação conferiu login pelo fluxo atual, entrada na visão do time, busca, favoritos, calculadora, gráficos de uma competência preenchida, link de pessoa/mês da RAI, alternância de submódulos, dashboard do NAC, troca de meses, GOL, visualizações das férias, dias/zoom do mapa da sala, abas dos POPs, senha e painel administrativo originais, exportação HTML, perfil e saída. O teste de frontend não efetuou envios de documentos pela Lexio.

## Pendências e limites que permanecem

**1. GLPI: implementação ausente no material recebido.** O servidor referencia `glpi_queue`, mas o pacote enviado não contém a fila original completa, o arquivo de opções e o executor GLPI. O card inicial também não fornece um anexo operacional no seed recebido. Não é possível validar a extração real sem esses arquivos. A resposta explicativa não é um robô novo nem uma simulação.

**2. O login atual em modo profile não é SSO Microsoft.** Trata-se de identificação pelo email do diretório, sem verificar a titularidade da conta Microsoft. Isso já era o comportamento do projeto e foi mantido para não trocar o modelo de acesso durante a revisão. O registro de acessos dos POPs identifica o perfil selecionado na sessão; não constitui prova de autenticação Microsoft. A administração continua com a senha existente.

**3. Configuração do executor contém token.** O arquivo `robo/config.json` foi preservado na cópia de trabalho privada para referência, mas não foi colocado nos ZIPs de entrega. O exemplo não contém segredo. Se o arquivo já tiver sido versionado, `.gitignore` sozinho não o remove do histórico. Se houve exposição, substitua o token no serviço e no executor; esta revisão não fez a troca.

**4. A base do banco não vem no ZIP do GitHub.** Importações, fotos e alterações que estão no Neon não foram inspecionadas ou modificadas. Os testes usaram as fontes iniciais recebidas e dados sintéticos. O resultado visual vazio de uma competência sem relatório não foi preenchido com números inventados. O pacote não recupera meses ausentes do banco nem restaura uma cópia de produção.

**5. Serviços externos precisam de validação no ambiente real.** Envio/assinatura Lexio, extração GLPI, autenticação Microsoft real, telas autenticadas do SharePoint/Power BI e permissões corporativas não foram executados com contas do escritório. Bloqueios de incorporação dessas plataformas não são eliminados por CSS ou por este menu.

**6. Desempenho em produção não foi certificado.** Houve melhora no caminho de navegação e no reaproveitamento de trabalho estático, mas o tempo real depende do serviço, banco, rede e computador. O ensaio local de 30 leituras não é um teste de carga do Render/Neon nem garante uma capacidade/SLA. Não houve alteração de plano, contratação ou publicação.

**7. Excel muito grande depende da máquina e do motor no navegador.** Foi validada uma planilha sintética pequena, não um lote real de três arquivos de 1 GB nem toda combinação de fórmulas/macros/objetos. O download e a execução do motor WebAssembly na rede corporativa precisam permanecer disponíveis. Não foram alterados os limites ou as regras do motor nesta revisão.

## Como manter

Use o menu comum para novos acessos transversais e mantenha os comandos específicos dentro de seus módulos. Novos componentes visuais podem reutilizar os padrões de `cj/ui/workspace.css`. Continue validando qualquer permissão no servidor, não apenas escondendo botões. Ao atualizar fontes ou importadores, valide primeiro em ambiente de teste com cópia do banco e preserve as confirmações de substituição por competência.

Para instalar esta versão, siga **ATUALIZAR_CENTRAL_REVISADA.md**. Os guias anteriores são referências históricas. Os dois ZIPs têm caminhos relativos à raiz do repositório; não é necessário criar um repositório novo nem recriar o banco.
