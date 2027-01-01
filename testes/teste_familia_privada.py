import tempfile
import unittest
from argparse import Namespace
from pathlib import Path
from ferramentas import motor, familia_privada as geracoes


class Geracoes(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.base = Path(pasta.name)
        self.db = motor.abrir(self.base)
        self.addCleanup(self.db.close)
        self.incluir(1, "Titular fictício")

    def incluir(self, pos, nome, obito=None):
        a = Namespace(
            chave="ramo",
            pos=pos,
            nome=nome,
            fonte="relato",
            detalhe="teste",
            obito=obito,
        )
        with self.db:
            geracoes.registrar(self.db, a, motor.planejar)

    def test_sem_falecido(self):
        self.incluir(2, "Pai <teste>")
        self.incluir(5, "Avó fictícia")
        self.incluir(11, "?")
        self.assertEqual(motor.saldo(self.db), {"pendente": 7})
        self.assertEqual(len(motor.fila(self.db)), 7)
        motor.arvore(self.db, self.base)
        pagina = (self.base / "arvore-investigacao.html").read_text()
        self.assertIn("Pai &lt;teste&gt;", pagina)
        self.assertIn("mãe · a identificar", pagina)
        self.assertNotIn("óbito informado", pagina)

    def test_expande_uma_vez(self):
        self.incluir(2, "?")
        for _ in range(2):
            self.incluir(2, "Pai fictício", "Ficha fictícia")
        self.assertEqual(sum(motor.saldo(self.db).values()), 191)
        self.assertEqual(
            self.db.execute("SELECT count(*) FROM tarefas WHERE ordem>1000").fetchone()[
                0
            ],
            176,
        )

    def test_painel(self):
        self.incluir(2, "Pai fictício", "Óbito informado")
        pagina = geracoes.painel(self.db, self.base, "ramo")
        self.assertTrue(pagina.is_file())
        self.assertNotIn("Titular fictício", pagina.read_text())

    def test_conflitos(self):
        for args in [
            (5, "Sem descendente"),
            (1, "Outro"),
            (2, "?", "óbito"),
            (2, "Teste", " "),
        ]:
            with self.assertRaises(ValueError):
                self.incluir(*args)
        self.assertEqual(motor.saldo(self.db), {"pendente": 7})

    def test_retomada(self):
        motor.caminhos.pagina(self.db, 5, "Acervo", 1, 1, "Única entrada", 1, 1)
        for t in motor.fila(self.db):
            motor.registrar(self.db, t["id"], "conferida", "local", "leitura")
        self.incluir(1, "Titular fictício")
        self.assertFalse(motor.fila(self.db))
        self.incluir(2, "Pai fictício")
        self.assertEqual(len(motor.fila(self.db)), 3)

    def test_catalogo_parcial(self):
        for numero in range(1, 18):
            with self.assertRaises(ValueError):
                motor.registrar(self.db, 5, "conferida", "Acervo", "Parcial")
            motor.caminhos.pagina(
                self.db, 5, "Acervo", numero, 1, "Unidade conferida", 17, 1
            )
        motor.registrar(self.db, 5, "conferida", "Acervo", "Todas as unidades")

    def test_retomada_sem_pedido(self):
        self.incluir(2, "Pai fictício", "Relato")
        with self.db:
            self.db.execute("DELETE FROM versoes WHERE nome='pesquisa-autonoma'")
            self.db.execute("UPDATE tarefas SET acao='ramo · preparar pedido privado' WHERE ordem=-2")
        antes = motor.saldo(self.db)
        db = motor.abrir(self.base)
        self.addCleanup(db.close)
        self.assertEqual(antes, motor.saldo(db))
        fila = motor.fila(db)
        self.assertEqual(fila[-1]["acao"], "ramo · " + geracoes.ACOES[-2])
        self.assertFalse(any("preparar pedido" in t["acao"] for t in fila))

    def test_prioridade_obito(self):
        self.incluir(2, "Pai fictício", "Relato de óbito")
        self.assertEqual(motor.fila(self.db)[0]["nome"], "Pai fictício")

    def test_homonimos(self):
        self.incluir(2, "Pai fictício", "Relato de óbito")
        for tipo, codigo, fonte in [
            ("nome", "A", "livro"),
            ("vinculo", "B", "jornal"),
            ("contradicao", "B", "livro"),
        ]:
            geracoes.candidato(
                self.db, "asc/ramo/2", codigo, fonte, "data fictícia", tipo, "<nota>"
            )
        linhas = list(geracoes.comparar(self.db))
        self.assertIn("sem vínculo", linhas[0])
        self.assertIn("conflito", linhas[2])
        self.assertEqual(
            self.db.execute("SELECT COUNT(*) FROM familiares").fetchone()[0], 2
        )
        motor.arvore(self.db, self.base)
        self.assertIn(
            "&lt;nota&gt;", (self.base / "arvore-investigacao.html").read_text()
        )

    def test_sem_falecido_nao_cria_candidato(self):
        with self.assertRaises(ValueError):
            geracoes.candidato(
                self.db, "privado/ramo", "A", "fonte", "evento", "nome", "nota"
            )
