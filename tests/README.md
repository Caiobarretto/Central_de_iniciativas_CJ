# Testes da revisão

Execute na raiz do projeto em ambiente de desenvolvimento:

```text
python -m unittest discover -s tests -v
```

Os testes substituem a configuração do banco apenas dentro do processo de teste, criam um diretório temporário e usam uma senha temporária gerada. Não acessam DATABASE_URL/Neon, não executam robôs e não enviam documentos. Não use o servidor de testes como serviço de produção.

A suíte cobre autenticação/escopos existentes, CSRF, consultas dos módulos, NAC por competência, registro de acessos dos POPs, proposta/aprovação de férias, saída, cache dos recursos visuais, leituras concorrentes locais e processamento de um XLSX sintético pelo motor recebido.

Os testes em navegador foram executados separadamente no ambiente de revisão. A verificação posterior ao deploy está no guia de atualização. Estes testes locais não substituem uma validação com o banco e os serviços externos reais.
