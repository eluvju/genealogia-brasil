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
        self.assertEqual(len(motor.fila(db)), 27)
        self.assertEqual(motor.fila(db)[0]['id'], 2)

    def test_expansao(self):
        with self.db:
            motor.registrar(self.db, 1, 'pista', 'Jornal', 'Nome citado',
                            [('b', 'pai', 'Pai fictício')])
        self.assertEqual(len(motor.fila(self.db)), 27)
        with self.db:
            motor.planejar(self.db,'b','Pai fictício','','Óbito fictício',1,'pai')
        self.assertEqual(len(motor.fila(self.db)), 55)
        self.assertEqual(motor.fila(self.db)[0]['nome'], 'Pai fictício')

    def test_transacao(self):
        with self.assertRaises(ValueError), self.db:
            motor.registrar(self.db,1,'pista','Jornal','Teste',[('a','pai','Outro')])
        self.assertEqual(len(motor.fila(self.db)),28)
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

    def test_roteiro_completo(self):
        tarefas = self.db.execute("SELECT ordem,acao FROM tarefas WHERE ordem>1000 ORDER BY ordem").fetchall()
        self.assertEqual([r[0]-1000 for r in tarefas],list(range(1,177)))
        for ordem,acao in tarefas:
            self.assertTrue(acao.endswith(motor.caminhos.CAMINHOS[ordem-1000]))
        self.assertEqual(motor.saldo(self.db),{'pendente':28,'avaliar':156})
        for g in motor.caminhos.GRUPOS:
            motor.caminhos.ativar(self.db,'a',g,'Teste',True)
        self.assertEqual(len(motor.fila(self.db)),184)

    def test_migracao_153(self):
        with self.db:
            self.db.execute("DELETE FROM tarefas WHERE ordem > 1153")
            self.db.execute("UPDATE versoes SET nome='roteiro153' WHERE nome='roteiro176'")
            motor.caminhos.pagina(self.db,4,'A',1,20,'Primeira',992,20)
        for _ in range(2):
            db = motor.abrir(self.base)
            self.addCleanup(db.close)
            self.assertEqual(sum(motor.saldo(db).values()), 184)
            self.assertIn('página 2 (20/992', motor.fila(db)[0]['acao'])

    def test_migracao_168_preserva_diario(self):
        with self.db:
            self.db.execute("DELETE FROM tarefas WHERE ordem > 1168")
            self.db.execute("DELETE FROM versoes WHERE nome='autonomia-176'")
            motor.caminhos.pagina(self.db, 4, 'A', 1, 20, 'Primeira', 992, 20)
            self.db.execute("UPDATE versoes SET nome='roteiro168' WHERE nome='roteiro176'")
            motor.registrar(self.db, 1, 'sem_resultado', 'Índice', 'Controle conferido', unica=True)
        anterior = list(self.db.execute("SELECT * FROM tarefas ORDER BY id"))
        diario = list(self.db.execute("SELECT * FROM diario"))
        for _ in range(2):
            motor.caminhos.instalar(self.db)
            self.assertEqual(anterior, list(self.db.execute("SELECT * FROM tarefas WHERE ordem<=1168 ORDER BY id")))
            self.assertEqual(diario, list(self.db.execute("SELECT * FROM diario")))
            self.assertIn('página 2 (20/992', motor.fila(self.db)[0]['acao'])
            novas = self.db.execute("SELECT estado FROM tarefas WHERE ordem>1168").fetchall()
            self.assertEqual([r[0] for r in novas], ['avaliar'] * 8)
        self.assertNotIn('revisar', motor.caminhos.GRUPOS)

    def test_autonomia_do_fork(self):
        raiz = Path(__file__).resolve().parents[1]
        for arquivo in ['CLAUDE.md'] + [
            f'.claude/skills/{nome}/SKILL.md'
            for nome in ('comecar', 'proxima-rodada', 'pesquisar-ramo')
        ]:
            with self.subTest(arquivo=arquivo):
                texto = (raiz / arquivo).read_text(encoding='utf8')
                self.assertIn('Pesquise sem entrevista por padrão', texto)
                self.assertIn('Não peça documentos, fotos, buscas em casa ou contato com familiares', texto)
                self.assertIn('Se houver outra ação permitida, execute-a sem perguntar', texto)
                self.assertNotRegex(texto, r'(?im)^\s*[-*]\s+\**Você (pergunta|pede)\b')
        for n, texto in motor.caminhos.CAMINHOS.items():
            if motor.caminhos.GRUPO[n] not in motor.caminhos.RESTRITOS:
                with self.subTest(caminho=n):
                    self.assertNotRegex(texto, r'(?i)\b(peça|pergunte|envie|contate|perguntar na família)\b')
        self.assertEqual(motor.caminhos.GRUPOS['pedidos'], (69, 79))
        self.assertEqual(motor.caminhos.GRUPOS['entrevista'], (4,))
        self.assertIn('pedido explícito', motor.caminhos.CAMINHOS[4])

    def test_caminhos_apenas_leitura(self):
        for numero in (93, 174):
            texto = motor.caminhos.CAMINHOS[numero]
            self.assertIn('Somente leitura', texto)
            self.assertNotRegex(texto, r'(?i)formulário|por pedido|para escrever a ela')

    def test_entrevista_legada_encerrada(self):
        with self.db:
            self.assertIsNotNone(self.db.execute("SELECT 1 FROM versoes WHERE nome='autonomia-176'").fetchone())
            self.db.execute("DELETE FROM versoes WHERE nome='leitura-176'")
            self.db.execute("UPDATE tarefas SET acao='Texto anterior' WHERE ordem IN (1093,1174)")
            self.db.execute("UPDATE tarefas SET estado='descartada', acao='Texto antigo' WHERE ordem=1004")
        motor.caminhos.instalar(self.db)
        for n in (93, 174):
            acao = self.db.execute("SELECT acao FROM tarefas WHERE ordem=?", (1000+n,)).fetchone()[0]
            self.assertIn('Somente leitura', acao)
        t = self.db.execute("SELECT id, estado, acao FROM tarefas WHERE ordem=1004").fetchone()
        self.assertEqual(t['estado'], 'descartada')
        self.assertIn('pedido explícito', t['acao'])
        motor.caminhos.reabrir(self.db, t['id'], 'Nova informação')
        self.assertNotIn(t['id'], [r['id'] for r in motor.fila(self.db)])

    def test_pedidos_legados_e_reabertura(self):
        with self.db:
            self.db.execute("DELETE FROM versoes WHERE nome='autonomia-176'")
            self.db.execute("UPDATE tarefas SET estado='pendente', acao='Pedir documento' WHERE ordem IN (1069,1079)")
            self.db.execute("UPDATE tarefas SET acao='Perguntar na família' WHERE ordem=1152")
        motor.caminhos.instalar(self.db)
        motor.caminhos.ativar(self.db, "a", "arquivo", "Acervo aberto")
        motor.caminhos.ativar(self.db, "a", "imigracao", "Pista")
        self.assertFalse(any('Perguntar na família' in t['acao'] for t in motor.fila(self.db)))
        for grupo, numero in [('pedidos', 69), ('pedidos', 79), ('entrevista', 4)]:
            tarefa = self.db.execute("SELECT id FROM tarefas WHERE ordem=?", (1000 + numero,)).fetchone()[0]
            self.assertNotIn(tarefa, [t['id'] for t in motor.fila(self.db)])
            motor.registrar(self.db, tarefa, 'descartada', 'Dossiê', 'Sem solicitação')
            motor.caminhos.reabrir(self.db, tarefa, 'Nova pista')
            with self.assertRaises(ValueError):
                motor.caminhos.ativar(self.db, 'a', grupo, 'Sem autorização')
            with self.assertRaises(ValueError):
                motor.registrar(self.db, tarefa, 'conferida', 'Arquivo', 'Sem autorização')
            self.assertNotIn(tarefa, [t['id'] for t in motor.fila(self.db)])

    def test_entrevista_opcional(self):
        self.assertIn("C004", motor.caminhos.triagem(self.db)[-1]["acao"])
        with self.assertRaises(ValueError):
            motor.caminhos.ativar(self.db, "a", "entrevista", "Avós vivos")
        motor.caminhos.ativar(self.db, "a", "entrevista", "Pedido expresso", True)
        with self.db:
            self.db.execute("DELETE FROM versoes WHERE nome='entrevista-guiada'")
            self.db.execute("UPDATE tarefas SET acao='Texto antigo' WHERE ordem=1004")
        motor.caminhos.instalar(self.db)
        self.assertIn("pedido explícito", motor.caminhos.triagem(self.db)[-1]["acao"])

    def test_opcional(self):
        with self.assertRaises(ValueError):
            motor.caminhos.ativar(self.db,'a','opcional','Custo alto')
        motor.caminhos.ativar(self.db,'a','opcional','Consentimento',True)
        t=self.db.execute("SELECT id FROM tarefas WHERE ordem=1124").fetchone()[0]
        motor.registrar(self.db,t,'bloqueada','Arquivo','Fechado')
        motor.caminhos.reabrir(self.db,t,'Nova tentativa')
        self.assertEqual(self.db.execute('SELECT estado FROM tarefas WHERE id=?',(t,)).fetchone()[0],'avaliar')

    def test_paginacao_992(self):
        with self.db:
            motor.caminhos.pagina(self.db,4,'A',1,20,'Primeira',992,20)
        db=motor.abrir(self.base)
        self.addCleanup(db.close)
        self.assertIn('página 2 (20/992',motor.fila(db)[0]['acao'])
        for estado in ['sem_resultado','pista','descartada','conferida']:
            with self.assertRaises(ValueError):
                motor.registrar(db,4,estado,'A','Sem pista',unica=True)
        for numero in [1,3]:
            with self.assertRaises(ValueError):
                motor.caminhos.pagina(db,4,'A',numero,20,'Salto')
        with self.assertRaises(ValueError):
            motor.caminhos.pagina(db,4,'A',2,20,'Fim falso',ultima=True)
        for i in range(2,50):
            motor.caminhos.pagina(db,4,'A',i,20,'Conferida')
        with self.assertRaises(ValueError):
            motor.caminhos.pagina(db,4,'A',50,11,'Faltou um')
        motor.caminhos.pagina(db,4,'A',50,12,'Fim')
        self.assertIn('992/992',next(motor.caminhos.cobertura(db)))
        motor.registrar(db,4,'sem_resultado','A','Sem correspondência')

    def test_varias_consultas(self):
        for fonte in ['A','B']:
            motor.caminhos.pagina(self.db,3,fonte,1,12,'Início')
        motor.caminhos.pagina(self.db,3,'A',2,8,'Última',ultima=True)
        with self.assertRaises(ValueError):
            motor.registrar(self.db,3,'sem_resultado','A','Ainda falta B')
        motor.registrar(self.db,3,'bloqueada','B','Exige login')
        motor.caminhos.reabrir(self.db,3,'Retomar')
        self.assertIn('B → página 2',motor.fila(self.db)[0]['acao'])
        motor.caminhos.pagina(self.db,3,'B',2,2,'Fim',ultima=True)
        motor.registrar(self.db,3,'sem_resultado','A e B','Verificadas')

    def test_zero(self):
        with self.assertRaises(ValueError):
            motor.registrar(self.db,1,'sem_resultado','fonte','Sem cobertura')
        motor.caminhos.pagina(self.db,1,'fonte',1,0,'Busca de controle',0,20)
        motor.registrar(self.db,1,'sem_resultado','fonte','Índice vazio')

    def test_migracao(self):
        with self.db:
            self.db.execute('DELETE FROM versoes')
            self.db.execute('DELETE FROM tarefas WHERE ordem>1000')
            self.db.execute("UPDATE tarefas SET estado='sem_resultado' WHERE id=4")
            self.db.execute("INSERT INTO diario(tarefa,estado,fonte,nota) VALUES(4,'sem_resultado','A','Primeira página de 992 resultados')")
        motor.caminhos.instalar(self.db)
        motor.caminhos.instalar(self.db)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM diario').fetchone()[0],2)
        self.assertEqual(len(motor.fila(self.db)),28)
        with self.assertRaises(ValueError):
            motor.registrar(self.db,4,'sem_resultado','A','Fim',unica=True)
        motor.caminhos.pagina(self.db,4,'B',1,0,'Zero',0,20)
        with self.assertRaises(ValueError):
            motor.registrar(self.db,4,'sem_resultado','B','Sem pista')
        self.assertIn('0/992', motor.fila(self.db)[0]['acao'])
        motor.caminhos.pagina(self.db,4,'A',1,20,'Retomada',992,20)
        self.assertIn('20/992', motor.fila(self.db)[0]['acao'])

    def test_redes_somente_pista(self):
        t=self.db.execute('SELECT id FROM tarefas WHERE ordem=7').fetchone()[0]
        for estado,fonte,parentes in [('conferida','https://example.org',[]),
              ('pista','sem link',[]),('pista','https://example.org',[('b','pai','Exemplo')])]:
            with self.assertRaises(ValueError):
                motor.registrar(self.db,t,estado,fonte,'Teste',parentes)
        motor.registrar(self.db,t,'pista','https://example.org/nota','Conferir em registro civil')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM pessoas').fetchone()[0],1)
