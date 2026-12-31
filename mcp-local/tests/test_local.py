import asyncio
import json
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from tools.fontes import GUIAS, buscar_fontes

ROOT = Path(__file__).resolve().parents[1]


class Catalogo(unittest.TestCase):
    def test_guias(self):
        for uf in [*GUIAS, "BR", "AM", "RR"]:
            with self.subTest(uf=uf):
                self.assertTrue(buscar_fontes(uf)["fontes"])
        self.assertTrue(buscar_fontes("RR")["sem_guia_estadual"])
        self.assertFalse(buscar_fontes("MG", "zzz_sem_resultado")["fontes"])


class Protocolo(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.keys = {k: secrets.token_urlsafe(32) for k in ("a", "b")}
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}/mcp"
        self.env = dict(os.environ, RAIZES_DB=tmp.name + "/teste.sqlite", RAIZES_PORT=str(port),
                        RAIZES_CONTAS=json.dumps(self.keys))
        self.start_server()

    def start_server(self):
        self.proc = subprocess.Popen([sys.executable, "server.py"], env=self.env, cwd=ROOT)
        self.addCleanup(self.stop_server)
        with httpx.Client(trust_env=False) as client:
            for _ in range(150):
                if self.proc.poll() is not None:
                    self.fail("Servidor encerrou")
                try:
                    self.assertEqual(client.post(self.url).status_code, 401)
                    return
                except httpx.ConnectError:
                    time.sleep(.05)
        self.fail("Servidor indisponível")

    def stop_server(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            self.proc.wait(timeout=5)

    @asynccontextmanager
    async def session(self, conta):
        headers = {"Authorization": "Bearer " + self.keys[conta]}
        async with httpx.AsyncClient(headers=headers, trust_env=False) as client:
            async with streamable_http_client(self.url, http_client=client) as (r, w, _):
                async with ClientSession(r, w) as session:
                    await session.initialize()
                    yield session

    async def call(self, s, tool, **args):
        r = await s.call_tool(tool, args)
        self.assertFalse(r.isError, r.content)
        return json.loads(r.content[0].text)

    async def test_fluxo(self):
        async with self.session("a") as a:
            self.assertEqual(len((await a.list_tools()).tools), 5)
            p = await self.call(a, "iniciar_pesquisa", nome="Aurora Fictícia")
            fontes = await self.call(a, "buscar_fontes", uf="mg", tema="imigrantes")
            self.assertIn("siaapm.cultura.mg.gov.br", fontes["fontes"][0]["url"])
            self.assertTrue((await a.call_tool("buscar_fontes", {"uf": "../"})).isError)
            dados = dict(filho_id=p["pessoa"]["id"], nome="Luz Inventada", vinculo="mãe",
                         origem="relato", referencia="Entrevista fictícia")
            await self.call(a, "registrar_parente", **dados)
            self.assertTrue((await a.call_tool("registrar_parente", dados)).isError)
            await self.call(a, "registrar_parente", **dict(dados, nome="Sol Inventado", vinculo="pai", origem="hipótese"))
        await asyncio.to_thread(self.stop_server)
        await asyncio.to_thread(self.start_server)
        async with self.session("a") as a:
            self.assertEqual(len((await self.call(a,"continuar_pesquisa"))["pessoas"]),3)
            arv = await self.call(a, "gerar_arvore")
            self.assertIn("Luz Inventada", arv["arvore"])
            self.assertNotIn("Sol Inventado", arv["arvore"])
            self.assertIn("Sol Inventado", arv["hipoteses"][0])

    async def test_isolamento(self):
        async with httpx.AsyncClient(trust_env=False) as http:
            self.assertEqual((await http.post(self.url, headers={"Authorization":"Bearer invalido"})).status_code,401)
        async with self.session("a") as a, self.session("b") as b:
            pa, pb = await asyncio.gather(*(self.call(s,"iniciar_pesquisa",nome=n)
                                            for s,n in [(a,"Fictícia A"),(b,"Fictícia B")]))
            self.assertTrue((await b.call_tool("registrar_parente",dict(nome="Teste",filho_id=pa["pessoa"]["id"],
                vinculo="pai", origem="relato",referencia="Teste"))).isError)
            for s, p in [(a,pa),(b,pb)]:
                self.assertEqual((await self.call(s,"continuar_pesquisa"))["pessoas"],[p["pessoa"]])

    async def test_entradas_invalidas(self):
        async with self.session("a") as a:
            for nome in ["   ", "x"*241, "duas\nlinhas"]:
                self.assertTrue((await a.call_tool("iniciar_pesquisa", {"nome":nome})).isError)
            self.assertEqual((await self.call(a, "continuar_pesquisa"))["pessoas"], [])
            p = await self.call(a, "iniciar_pesquisa", nome="Teste")
            self.assertTrue((await a.call_tool("iniciar_pesquisa", {"nome":"Outra raiz"})).isError)
            rel = dict(filho_id=p["pessoa"]["id"], nome="Teste 2", vinculo="pai",
                       origem="provado", referencia="mesmo sobrenome")
            self.assertTrue((await a.call_tool("registrar_parente", rel)).isError)
            rel["origem"] = "hipótese"
            pai = await self.call(a, "registrar_parente", **rel)
            await self.call(a, "registrar_parente", **dict(rel, filho_id=pai["id"],
                            nome="Teste 3", origem="documento informado", referencia="Livro fictício"))
            arv = await self.call(a,"gerar_arvore")
            self.assertEqual(arv["arvore"], "Teste")
            self.assertEqual(len(arv["hipoteses"]), 2)
