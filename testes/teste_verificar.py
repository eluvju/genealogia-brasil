"""verificar.py: a peneira antes do FamilySearch. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ferramentas"))
import verificar  # noqa: E402

HOJE = 2026
CODIGO = "ABCD" + "-123"  # inventado, e montado aqui para o confere.py não tomar por ficha de verdade


def ficha(pos, nome, nasc, morte, **mais):
    return {"pos": pos, "nome": nome, "sexo": "F" if pos % 2 else "M", "nivel": "provado", "nasc": {"ano": nasc, "texto": str(nasc)}, "morte": {"ano": morte, "texto": str(morte)}, **mais}


def familia():
    pessoas = [
        {"pos": 1, "nome": "Zelda Ximbica", "sexo": "F", "nivel": "provado", "vivo": True, "nasc": {"ano": 1990}},
        {"pos": 2, "nome": "Zeno Ximbica", "sexo": "M", "nivel": "provado", "vivo": True, "nasc": {"ano": 1955}},
        ficha(4, "Tomé Jatobá", 1920, 1990),
        ficha(8, "Bento Jatobá", 1890, 1950),
        ficha(9, "Rita Curió", 1895, 1960),
    ]
    documentos = [{
        "slug": "batismo-tome", "tipo": "batismo", "titulo": "Batismo de Tomé Jatobá", "ano": 1920, "lido": "foto", "link": "https://exemplo.org/livro-3",
        "transcricao": "Batizei Tomé, filho de Bento Jatobá e de Rita Curió.",
        "papeis": [{"pos": 4, "papel": "o batizado"}, {"pos": 8, "papel": "pai do batizado"}, {"pos": 9, "papel": "mãe do batizado"}],
    }]
    return pessoas, documentos


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dados = Path(self.tmp.name) / "dados"
        self.dados.mkdir()
        self.registro = Path(self.tmp.name) / "verificacoes.csv"
        self.pessoas, self.documentos = familia()
        self.grava()

    def grava(self):
        for nome, v in (("pessoas", self.pessoas), ("documentos", self.documentos), ("lugares", [])):
            (self.dados / f"{nome}.json").write_text(json.dumps({nome: v}, ensure_ascii=False), "utf-8")

    def de(self, pos):
        return next(p for p in self.pessoas if p["pos"] == pos)

    def roda(self, *args):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            verificar.main([*args, "--dados", str(self.dados), "--registro", str(self.registro)], HOJE)
        return saida.getvalue()

    def situacao(self, pos):
        self.grava()
        return verificar.Peneira(self.dados, self.registro, HOJE).situacao(pos)

    def le(self, nome="Bento Jatobá", filho="Tomé", ano="1920"):
        return self.roda("leu", "Bento Jatobá", "--nome", nome, "--filho", filho, "--ano", ano, "--quem", "outro leitor")


class Portas(Base):
    def test_as_tres_na_ordem(self):
        self.assertEqual(self.situacao(8)[0], "reler")
        self.assertIn("Bateu", self.le())
        self.assertEqual(self.situacao(8)[0], "procurar")
        self.roda("procurei", "Bento Jatobá", "--nao-existe")
        self.assertEqual(self.situacao(8)[0], "pronto")
        self.assertIn("PASSARAM NAS TRÊS PORTAS. Mostre a lista e espere o sim: 1\n  Bento Jatobá", self.roda())

    def test_so_procurar_nao_basta(self):
        self.roda("procurei", "Bento Jatobá", "--codigo", CODIGO.lower())
        self.assertEqual(self.situacao(8)[0], "reler")

    def test_ficha_que_ja_tem_codigo_dispensa_a_procura(self):
        self.de(8)["id"] = CODIGO
        self.grava()
        self.le()
        self.assertEqual(self.situacao(8)[0], "pronto")

    def test_grafia_antiga_bate(self):
        self.de(8)["nome"] = "Manuel Jatobá"
        self.grava()
        self.assertIn("Bateu", self.roda("leu", "Manuel Jatobá", "--nome", "Manoel Jatobá", "--filho", "Thomé Jatobá", "--ano", "1920", "--quem", "x"))


class Conta(Base):
    def barrado(self, trecho, pos=8):
        s, motivos = self.situacao(pos)
        self.assertEqual(s, "barrado")
        self.assertIn(trecho, " / ".join(motivos))

    def test_provavel(self):
        self.de(8)["nivel"] = "provavel"
        self.barrado("não está provado")

    def test_papel_so_no_indice(self):
        self.documentos[0]["lido"] = "resumo"
        self.barrado("nenhum papel lido diz que Tomé Jatobá é filho")

    def test_sem_papel(self):
        self.documentos = []
        self.barrado("nenhum papel lido")

    def test_pesa_contra(self):
        self.de(8)["passo"] = {"contra": "Há outro Bento na vila."}
        self.barrado("Há outro Bento na vila")

    def test_alerta(self):
        self.de(8)["alerta"] = "Data duvidosa."
        self.barrado("Data duvidosa")

    def test_datas_que_nao_fecham(self):
        self.de(8)["nasc"] = {"ano": 1915, "texto": "1915"}
        self.barrado("a conta não fecha")

    def test_papel_que_discorda(self):
        outro = dict(self.documentos[0], slug="obito-tome", tipo="óbito", titulo="Óbito de Tomé Jatobá", ano=1990, link="https://exemplo.org/livro-9",
                     papeis=[{"pos": 4, "papel": "o falecido"}, {"nome": "Simão Angico", "papel": "pai do falecido"}], transcricao="Faleceu Tomé, filho de Simão Angico.")
        self.documentos.append(outro)
        self.barrado("um papel discorda")

    def test_barrado_nao_aceita_releitura(self):
        self.de(8)["nivel"] = "provavel"
        self.grava()
        with self.assertRaises(SystemExit) as e:
            self.le()
        self.assertIn("ainda não pode ir", str(e.exception))
        self.assertFalse(self.registro.exists())


class AsCegas(Base):
    def test_o_pedido_nao_da_a_resposta(self):
        pedido = self.roda("reler", "Bento Jatobá").split("Depois, anote")[0]
        for resposta in ("Bento", "Jatobá", "Tomé", "1920", "batismo-tome"):
            self.assertNotIn(resposta, pedido)
        self.assertIn("pai do batizado", pedido)
        self.assertIn("https://exemplo.org/livro-3", pedido)

    def test_nao_bateu_barra_e_nao_conta_o_esperado(self):
        saida = self.le(nome="Simão Angico", filho="José", ano="1921")
        self.assertIn("NÃO BATEU: o nome da pessoa, o nome do filho ou da filha, o ano do papel", saida)
        for resposta in ("Tomé", "1920"):
            self.assertNotIn(resposta, saida)
        self.assertEqual(self.situacao(8)[0], "barrado")

    def test_so_o_primeiro_nome_nao_basta(self):
        self.assertIn("NÃO BATEU: o nome da pessoa.", self.le(nome="Bento"))

    def test_sobrenome_que_tambem_e_prenome(self):
        for nome, lido in (("Bento Tomé", "Bento Tomé"), ("Bento Tomé", "Bento Thomé"), ("Bento Vicente", "Bento Vicente"), ("Bento de Jesus", "Bento de Jesus")):
            self.registro.unlink(missing_ok=True)
            self.de(8)["nome"] = nome
            self.grava()
            self.assertIn("Bateu.", self.roda("leu", nome, "--nome", lido, "--filho", "Tomé", "--ano", "1920", "--quem", "x"), (nome, lido))

    def test_sobrenome_que_tambem_e_prenome_nao_vale_pela_metade(self):
        for nome, lido in (("Bento Tomé", "Bento"), ("Bento Tomé", "Bento Vicente"), ("Bento Tomé", "Tomé Bento"), ("Bento Tomé", "Rita Tomé"), ("Bento Tomé", "Bento Tomé Filho"), ("Bento Tomé", "Bento Tomé Neto"), ("Bento Tomé", "Bento Tomé filho"), ("Bento Tomé filho", "Bento Tomé"), ("Bento Tomé", "Bento Tomé neto"), ("Bento Tomé", "Bento Tomé de Jesus"), ("Bento de Jesus", "Bento")):
            self.registro.unlink(missing_ok=True)
            self.de(8)["nome"] = nome
            self.grava()
            self.assertIn("NÃO BATEU: o nome da pessoa", self.roda("leu", nome, "--nome", lido, "--filho", "Tomé", "--ano", "1920", "--quem", "x"), (nome, lido))

    def test_sem_o_filho_nao_anota(self):
        with self.assertRaises(SystemExit):
            self.roda("leu", "Bento Jatobá", "--nome", "Bento Jatobá", "--ano", "1920", "--quem", "x")
        self.assertFalse(self.registro.exists())


class Validade(Base):
    def setUp(self):
        super().setUp()
        self.le()
        self.roda("procurei", "Bento Jatobá", "--nao-existe")

    def test_mudou_a_data_volta_para_a_fila(self):
        self.assertEqual(self.situacao(8)[0], "pronto")
        self.de(8)["nasc"] = {"ano": 1889, "texto": "1889"}
        self.assertEqual(self.situacao(8)[0], "reler")

    def test_mudou_o_papel_volta_para_a_fila(self):
        self.documentos[0]["transcricao"] += " Foi padrinho Simão Angico."
        self.assertEqual(self.situacao(8)[0], "reler")

    def test_uma_pessoa_nao_vale_pela_outra(self):
        self.assertEqual(self.situacao(9)[0], "reler")


class Cuidados(Base):
    def test_gente_viva_nunca_aparece(self):
        self.documentos.append({"slug": "nasc-zeno", "tipo": "nascimento", "titulo": "Nascimento de Zeno Ximbica", "ano": 1955, "lido": "foto", "papeis": [{"pos": 2, "papel": "o registrado"}, {"pos": 4, "papel": "pai"}]})
        self.grava()
        tudo = self.roda("ver", "--quantos", "99") + self.roda("reler", "Tomé Jatobá")
        self.assertNotIn("Ximbica", tudo)
        with self.assertRaises(SystemExit) as e:
            self.roda("procurei", "Zeno Ximbica", "--nao-existe")
        self.assertNotIn("1955", str(e.exception))
        self.assertFalse(self.registro.exists())

    def test_so_escreve_no_registro(self):
        antes = {p.name: p.read_bytes() for p in self.dados.iterdir()}
        self.roda()
        self.assertFalse(self.registro.exists())
        self.le()
        self.assertEqual(antes, {p.name: p.read_bytes() for p in self.dados.iterdir()})
        self.assertTrue(self.registro.exists())

    def test_codigo_errado(self):
        with self.assertRaises(SystemExit):
            self.roda("procurei", "Bento Jatobá", "--codigo", "abc")

    def test_nome_nao_vira_comando(self):
        self.de(8)["nome"] = "Bento $(rm) `x` Jatobá"
        self.grava()
        saida = self.roda("reler", "8")
        self.assertNotIn("$(", saida)
        self.assertNotIn("`", saida)


if __name__ == "__main__":
    unittest.main()
