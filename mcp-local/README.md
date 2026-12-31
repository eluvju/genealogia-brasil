# Genealogia MCP local

Protótipo em Python 3.12 e 3.14, restrito ao endereço 127.0.0.1 e a famílias fictícias.
O catálogo em ../fontes vem de [Genealogia Brasil](https://github.com/jotage0410/genealogia-brasil/tree/81722468e5ff6dfd85ae548a9d3289b5de9d3bfc/fontes), sob a [licença MIT original](../LICENSE).

## Testes

Com as dependências de requirements.txt instaladas em ambiente isolado, execute
`python -m unittest -v`. A suíte gera credenciais temporárias, abre portas locais
efêmeras, usa o cliente do SDK MCP via Streamable HTTP e descarta as bases ao terminar.

## Servidor

O processo `python server.py` requer RAIZES_DB (caminho SQLite em diretório privado)
e RAIZES_CONTAS (objeto JSON que associa cada ID de conta estável a um token secreto
aleatório exclusivo, com pelo menos 32 caracteres ASCII). RAIZES_PORT é opcional,
com padrão 8765. Use o cabeçalho Authorization com esquema Bearer em /mcp.
As credenciais devem permanecer no ambiente do servidor e no cliente de transporte,
fora da conversa. Não publique esse servidor local.

## Limites

Uma pesquisa por conta. iniciar_pesquisa grava a raiz, registrar_parente acrescenta
pai ou mãe, continuar_pesquisa lê os registros e gerar_arvore mostra vínculos em texto.
Hipóteses e seus ascendentes ficam separados. A classificação é declarada pelo usuário.
Não há verificação automática de documentos, edição nem deduplicação de homônimos.

buscar_fontes seleciona até cinco sugestões das tabelas Markdown por UF e palavras
do tema. AM e RR usam o guia nacional com aviso. Não há consulta ao vivo, garantia de
cobertura por ano ou busca nominal. Não envie dados reais. SQLite local sem criptografia
aplicacional, sem OAuth, sem integração homologada com clientes externos.
