import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from ferramentas import executor, motor


class Executor(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.base = Path(pasta.name)
        self.db = motor.abrir(self.base)
        self.addCleanup(self.db.close)
        with self.db:
            motor.planejar(self.db, "a", "Teste fictício", "", "Relato fictício")
        self.n = 0
        self.sinal = "CONTINUAR"

    def rodar(self, acao, limite=3):
        def enviar(*args, **kwargs):
            self.assertIn("Não peça documentos nem contato com parentes", kwargs["input"])
            self.assertIn("Não ative grupos restritos", kwargs["input"])
            self.n += 1
            acao()
            return SimpleNamespace(returncode=0)

        with contextlib.redirect_stdout(io.StringIO()):
            return executor.executar(
                self.base, "teste", limite, 30, lambda _: (self.n, self.sinal), enviar
            )

    def pagina(self):
        with self.db:
            motor.caminhos.pagina(self.db, 1, "Arquivo", self.n, 20, "Leitura", 992, 20)

    def test_rodada_nao_pode_se_autorizar(self):
        def tentar():
            for grupo in motor.caminhos.RESTRITOS.intersection(motor.caminhos.GRUPOS):
                with self.assertRaisesRegex(ValueError, 'Rodadas automáticas'):
                    motor.caminhos.ativar(self.db, 'a', grupo, 'Teste', autorizado=True)
        self.assertEqual(self.rodar(tentar), 'sem progresso')

    def test_paginas(self):
        self.assertEqual(self.rodar(self.pagina), "limite de rodadas")
        self.assertEqual(self.n, 3)
        self.assertIn("60/992", motor.fila(self.db)[0]["acao"])
        self.assertFalse((self.base / "rodada.txt").exists())

    def test_retomada(self):
        self.rodar(self.pagina, 1)
        self.rodar(self.pagina, 1)
        self.assertIn("40/992", motor.fila(self.db)[0]["acao"])

    def test_sem_progresso(self):
        self.assertEqual(self.rodar(lambda: None), "sem progresso")
        self.assertEqual(self.n, 1)

    def test_pausa(self):
        self.sinal = "PAUSAR"
        self.assertEqual(self.rodar(self.pagina), "pausa do agente")
        self.assertEqual(self.n, 1)

    def test_parada_local(self):
        (self.base / "PAUSAR").touch()
        self.assertEqual(self.rodar(self.pagina), "pausa solicitada")
        self.assertEqual(self.n, 0)

    def test_bloqueio(self):
        with self.db:
            self.db.execute("UPDATE tarefas SET estado='bloqueada'")
        self.assertEqual(self.rodar(self.pagina), "bloqueios")
        self.assertEqual(self.n, 0)

    def test_negacao(self):
        self.sinal="NÃO CONTINUAR"
        self.assertEqual(self.rodar(self.pagina),"pausa do agente")
        self.assertEqual(self.n,1)
