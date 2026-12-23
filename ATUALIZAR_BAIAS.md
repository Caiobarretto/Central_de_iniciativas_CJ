# Atualização do mapa de baias da Central CJ

Substitui o desenho do PowerPoint por um mapa vetorial próprio, com baias alinhadas, nomes horizontais, códigos fixos, monitores e cadeiras. O desenho é esquemático e está organizado nos mesmos setores: parede superior, três ilhas e parede lateral.

## O que enviar ao GitHub

O módulo Lugares da sala deve estar instalado, como na tela que você enviou. Substitua somente estes três arquivos no repositório atual:

```text
lugares/app.js
lugares/index.html
lugares/style.css
```

Mantenha a pasta `lugares`, os arquivos de dados e todos os arquivos Python atuais. Não substitua o index principal da Central. Este pacote é uma atualização visual do módulo existente, e não um instalador completo da Central.

Depois de enviar os arquivos, faça deploy no Render e atualize a página com **Ctrl + F5**. Abra novamente **Lugares da sala**.

**Não altere o Start Command.** Se já instalou POPs, mantenha `pops_entry:application` e as opções atuais do Gunicorn. Se ainda usa outra entrada, mantenha a que já está funcionando. Não é necessário alterar banco, variáveis de ambiente ou requirements.

## O que mudou

- O mapa é desenhado diretamente no navegador, sem carregar nem sobrepor as imagens das baias do PowerPoint.
- Todas as mesas têm dimensões uniformes e os nomes ficam na horizontal.
- O mapa ocupa a largura da página no computador. O resumo da semana e os detalhes ficam abaixo, permitindo visualizar todas as baias no enquadramento inicial em telas largas.
- No celular, o mapa pode ser arrastado horizontalmente e ampliado. “Localizar no mapa” leva à baia do usuário.
- O destaque verde do usuário, a seleção, a busca por pessoa, a navegação entre dias e a consulta de outras datas continuam funcionando.
- Lugares sem pessoa indicada permanecem como “Sem indicação”; isso não significa disponibilidade para reserva. SJ e EST. AUD continuam como indicações coletivas.

A distribuição de pessoas em cada dia e os códigos dos 31 lugares são os mesmos. Os vínculos administrativos de nomes e e-mails salvos no banco não são alterados. O PDF e o PPT originais continuam disponíveis para download.

POPs, NAC/GOL, férias, RAI, resultados, login e os demais módulos não fazem parte desta alteração.

## Verificação

Validado em navegador local com os cinco dias úteis: 31 baias sem sobreposição, destaque do usuário, busca, seleção por teclado, zoom, mensagem de fim de semana e navegação no celular. O novo mapa não solicita as imagens antigas do PowerPoint. A hospedagem de produção não foi alterada nesta conversa.
