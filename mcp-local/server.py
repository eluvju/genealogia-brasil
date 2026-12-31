import json
import os
import secrets

import uvicorn
from mcp.server.fastmcp import FastMCP
from starlette.responses import Response

from tools.arvore import gerar_arvore
from tools.familia import cliente, continuar_pesquisa, registrar_parente
from tools.fontes import buscar_fontes
from tools.pesquisa import iniciar_pesquisa

mcp = FastMCP("Genealogia local", stateless_http=True, json_response=True,
              instructions="Piloto com dados fictícios. Retome os dados disponíveis. Pesquise sem entrevista por padrão. Não peça documentos. Uma pergunta por vez apenas se faltar o alvo ou houver impedimento geral. Só prepare perguntas para terceiros a pedido explícito. Nunca trate uma fonte indicada como prova.")
for ferramenta in (iniciar_pesquisa, buscar_fontes, registrar_parente, continuar_pesquisa, gerar_arvore):
    mcp.tool()(ferramenta)
http = mcp.streamable_http_app()
contas = json.loads(os.environ["RAIZES_CONTAS"])
if not contas or len(set(contas.values())) != len(contas) or any(
        not k.strip() or not isinstance(v, str) or not v.isascii() or len(v) < 32 for k, v in contas.items()):
    raise ValueError("Configure um token único de pelo menos 32 caracteres por conta.")


async def app(scope, receive, send):
    if scope["type"] != "http":
        return await http(scope, receive, send)
    auth = [v for k, v in scope["headers"] if k == b"authorization"]
    for conta, token in contas.items():
        if len(auth) == 1 and secrets.compare_digest(auth[0], b"Bearer " + token.encode()):
            contexto = cliente.set(conta)
            try:
                return await http(scope, receive, send)
            finally:
                cliente.reset(contexto)
    await Response(status_code=401)(scope, receive, send)


if __name__ == "__main__":
    os.umask(0o077)
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("RAIZES_PORT", "8765")), access_log=False)
