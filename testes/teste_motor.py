import tempfile
import unittest
from pathlib import Path

from ferramentas import motor


class Motor(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.base = Path(pasta.name)
        self.db = motor.abrir(self.base)
        self.addCleanup(self.db.close)
        self.raiz = ('a', 'Pessoa fictícia', 'Cidade', 'Registro fictício')
        with self.db:
            motor.planejar(self.db, *self.raiz)

    def test_retomada(self):
        with self.db:
            motor.planejar(self.db, *self.raiz)
            motor.registrar(self.db, 1, 'bloqueada', 'Arquivo', 'Login')
        db = motor.abrir(self.base)
        self.addCleanup(db.close)
        self.assertEqual(len(motor.fila(db)), 6)
        self.assertEqual(motor.fila(db)[0]['id'], 2)

    def test_expansao(self):
        with self.db:
            motor.registrar(self.db, 1, 'pista', 'Jornal', 'Nome citado',
                            [('b', 'pai', 'Pai fictício')])
        self.assertEqual(len(motor.fila(self.db)), 6)
        with self.db:
            motor.planejar(self.db,'b','Pai fictício','','Óbito fictício',1,'pai')
        self.assertEqual(len(motor.fila(self.db)), 13)
        self.assertEqual(motor.fila(self.db)[0]['nome'], 'Pai fictício')

    def test_transacao(self):
        with self.assertRaises(ValueError), self.db:
            motor.registrar(self.db,1,'pista','Jornal','Teste',[('a','pai','Outro')])
        self.assertEqual(len(motor.fila(self.db)),7)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM diario').fetchone()[0],0)

    def test_fonte_obrigatoria(self):
        with self.assertRaises(ValueError), self.db:
            motor.registrar(self.db,1,'descartada','','Sem fonte')

    def test_arvore(self):
        with self.db:
            motor.registrar(self.db,1,'pista','Jornal','<script>',[('c','mãe','Nome inventado')])
        motor.arvore(self.db,self.base)
        pagina = (self.base/'arvore-investigacao.html').read_text()
        self.assertNotIn('<script>',pagina)
        self.assertIn('mãe? Nome inventado',pagina)
        self.assertIn('suspensa',pagina)
