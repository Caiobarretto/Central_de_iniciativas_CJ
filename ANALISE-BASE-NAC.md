# Análise da base de contatos NAC

Arquivo analisado: Base B2 contatos - NAC.xlsx. Conferência em 30/12/2026. Dados pessoais e telefones foram omitidos deste relatório.

| Medida | Quantidade |
| --- | ---: |
| Registros de origem | 13.367 |
| Registros idênticos repetidos | 0 |
| Cadastros agrupados pelo importador | 8.673 |
| Vínculos de telefone com cadastro | 8.909 |
| Vínculos com formato brasileiro compatível | 6.472 |
| Vínculos com formato a conferir | 2.437 |
| Cadastros sem identificação nominal | 4.617 |
| Cadastros com indicação textual de advogado | 94 |
| Cadastros com indicação de autor/parte ou outros contatos | 552 |
| Outros cadastros nominais a confirmar | 3.410 |

Os vínculos de telefone não equivalem a linhas telefônicas únicas: um mesmo número pode estar em mais de um cadastro. Os números sem identificação são agrupados por contato, portanto 4.617 cadastros não equivalem à quantidade de linhas de origem sem nome (6.519).

Não é possível afirmar, somente com esse arquivo, quais contatos existem, pertencem a advogados ou respondem. “Formato compatível” é uma conferência de estrutura (país, DDD, comprimento e prefixo), não uma verificação da linha. Números ou identificadores fora do padrão ficam íntegros para revisão, sem cortes ou suposições de dígitos.

A base tem autores/partes e contatos de suporte, além dos possíveis advogados. Prefixos e nomes são pistas, não comprovação profissional. A confirmação de nome, OAB, titularidade e retorno deve ser feita pela equipe e fica separada da origem importada.

As etiquetas e encerramentos do B2 são preservados. Fechamento por inatividade não foi convertido em “não responde”. Nenhuma avaliação humana foi fabricada a partir da planilha.

No teste isolado, os 13.367 registros foram importados. Uma segunda importação do mesmo arquivo acrescentou zero registros; a avaliação manual criada para teste foi preservada. Esse resultado não mede a velocidade do Render/Neon de produção.
