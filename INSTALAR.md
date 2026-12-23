# Lugares da sala · Central CJ

Módulo adicional com a escala real do PowerPoint enviado. Ao abrir, mostra o dia atual em horário de Brasília e destaca o lugar do usuário identificado na Central. As abas permitem consultar os demais dias e o campo de data permite navegar por outras semanas.

## Instalar no GitHub e Render

1. Extraia este ZIP e envie **todo o seu conteúdo** para a raiz do mesmo repositório da Central, ao lado de `server.py` e `nac_entry.py`. A pasta `lugares` deve permanecer com esse nome e com todos os arquivos dentro dela. Não envie apenas o ZIP e não crie outra pasta envolvendo o módulo.
2. Mantenha os arquivos atuais da Central, do NAC, de autenticação e de banco. Este pacote acrescenta arquivos; não substitui o `index.html` da Central, o `server.py` ou o `nac_entry.py`.
3. No serviço da Central no Render, abra **Settings → Build & Deploy → Start Command** e use:

   ```text
   gunicorn seating_entry:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
   ```

4. Salve e faça o deploy do último commit. O Build Command permanece `pip install -r requirements.txt`. Mantenha as variáveis de ambiente atuais. Não é necessário instalar outra dependência.
5. Entre normalmente na Central. O botão **Lugares da sala** aparece na barra dos módulos, junto ao botão de Férias quando ele está identificado no HTML. O endereço do módulo é `/lugares`, no mesmo domínio da Central. Se a aba já estava aberta antes do deploy, atualize a página.

**Estrutura que precisa ficar no GitHub:**

```text
seating_entry.py
seating_addon.py
INSTALAR.md
lugares/
  central-nav.js
  index.html
  style.css
  app.js
  escala.json
  dia-1.png
  dia-2.png
  dia-3.png
  dia-4.png
  dia-5.png
  escala-original.pdf
  escala-original.pptx
```

O arquivo `lugares/index.html` é a nova tela. Não coloque esse conteúdo por cima do index atual da Central.

## Como a equipe usa

- O dia de hoje é selecionado automaticamente. Se a página continuar aberta após a meia-noite, acompanha a mudança no horário de Brasília enquanto estiver no modo Hoje.
- Clique nas abas de segunda a sexta para consultar os outros dias. Uma consulta manual permanece no dia escolhido até clicar em **Hoje**.
- O lugar vinculado ao usuário logado aparece em verde no mapa, com a etiqueta **SEU LUGAR**, e no cartão superior. **Minha semana** reúne as posições dos cinco dias.
- Clique em uma mesa ou pesquise um nome para localizar outra pessoa. No celular, amplie o mapa e arraste para os lados.
- PDF e PowerPoint originais ficam disponíveis para consulta e download pela equipe autenticada.
- Aos sábados e domingos, a tela informa que não existe escala desses dias no arquivo e mantém as abas dos dias úteis disponíveis.

## Conferir os nomes abreviados — admin

O módulo usa os usuários ativos já cadastrados na Central. Nomes com correspondência única são vinculados automaticamente. Apelidos conhecidos como Caio, Dani e Ray são comparados ao cadastro. Quando houver mais de uma pessoa possível, o sistema não escolhe uma delas sozinho.

1. Entre em **Administrar** na Central com sua senha administrativa.
2. Abra **Lugares da sala → Vincular nomes**. Esta opção exige a permissão administrativa **Central** ou **Usuários e e-mails**.
3. Para cada abreviação, selecione o cadastro correto e clique em **Salvar vínculo**. O vínculo é salvo no banco compartilhado e se aplica aos cinco dias; não precisa repetir no computador de cada integrante.
4. Nos lugares compartilhados, selecione os dois cadastros. No computador, use Ctrl/Cmd + clique para selecionar mais de uma pessoa. Para retirar uma associação automática, deixe a seleção vazia e salve.

**Conferência importante:** o PPT usa `CLARA /LAYLA` na segunda e `CLARA LAILA` nos demais dias indicados. As grafias foram preservadas como vínculos separados para você confirmar quem corresponde a cada uma. `CRIS`, `RAFA` e `JOAO` também podem exigir confirmação caso haja nomes semelhantes no diretório.

Se aparecer “Seu nome ainda não foi vinculado”, confirme a abreviação acima. Não significa ausência, trabalho remoto ou falta de acesso ao módulo.

## Escala e preservação dos dados

- Os cinco mapas reproduzem as posições, os nomes e as reservas do PPT enviado. Os códigos P01, I1-E1 etc. são referências acrescentadas para facilitar a localização, não numeração original do arquivo.
- A escala é semanal e recorrente: escolher uma data aplica o mapa do respectivo dia da semana. O arquivo não traz exceções por feriado nem vigência; não foram criadas regras para esses casos.
- “SJ” e “EST. AUD” permanecem como indicações coletivas do arquivo. Lugares sem nome não são anunciados como livres para reserva.
- Na segunda e na terça, o texto CORRESP está encoberto por INGRID D na mesma posição no slide. Foi mantida a indicação que aparece por cima, INGRID D.
- Os vínculos administrativos ficam nas tabelas adicionais `cj_seating_meta`, `cj_seating_links` e `cj_seating_audit`. Nenhuma tabela de acordos, resultados ou férias é apagada ou substituída.
- O módulo reutiliza o login existente. Para a equipe, não envia e-mails de outras pessoas na consulta da escala. A lista completa de e-mails só é acessível na configuração administrativa.

A escala deste pacote é a do PowerPoint anexado. Importar um novo PPT ou editar as posições das mesas pela interface não faz parte desta versão; alterar apenas o PPT de download não atualiza os mapas interativos.

## Reverter somente este módulo

Para voltar à entrada anterior, restaure o Start Command do Render para `gunicorn nac_entry:application --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120`. Os demais módulos permanecem como antes e os vínculos salvos não são apagados.

## Validação

Pacote verificado em ambiente local isolado: correspondência com os cinco slides; identificação de usuário; proteção dos arquivos e das edições; conflito entre alterações administrativas; navegação e visualização em computador e celular. Não foi publicado no GitHub nem no Render a partir desta conversa. Após instalar, confira com um usuário comum e com o admin.
