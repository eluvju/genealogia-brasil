"""proximo.py: o que fazer agora, em que ordem. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import buscas  # noqa: E402
import faltam  # noqa: E402
import proximo  # noqa: E402

HOJE = 2026


def gente(pos, nome, nasceu, morreu, nivel="provado", **mais):
    return {"pos": pos, "nome": nome, "anos": f"{nasceu} a {morreu}", "nivel": nivel, "sexo": "F" if pos % 2 else "M", "nasc": {"ano": nasceu, "lugar": "ipe"}, "morte": {"ano": morreu, "lugar": "ipe"}, **mais}


def papel(titulo, tipo, papeis, ano, lido="foto"):
    citados = [{"papel": k, **({"pos": v} if isinstance(v, int) else {"nome": v})} for k, v in papeis.items()]
    return {"slug": titulo.lower().replace(" ", "-"), "titulo": titulo, "tipo": tipo, "papeis": citados, "lido": lido, "ano": ano}


VIVOS = [{"pos": 1, "nome": "Zelda Ximbica", "vivo": True}, {"pos": 2, "nome": "Zico Ximbica", "vivo": True}]
FAMILIA = [*VIVOS, gente(4, "Bento Jatobá", 1900, 1960), gente(5, "Rita Curió", 1905, 1970), gente(8, "Simão Jatobá", 1870, 1930, "provavel"), gente(9, "Joana Ipê", 1875, 1940),
           gente(16, "Gaspar Jatobá", 1840, 1900), gente(17, "Ana Sabiá", 1845, 1910)]


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)

    def grava(self, pessoas=FAMILIA, docs=()):
        for nome, dados in (("pessoas", pessoas), ("documentos", list(docs)), ("lugares", [{"slug": "ipe", "nome": "Vila do Ipê", "regiao": "Bahia"}])):
            (self.pasta / f"{nome}.json").write_text(json.dumps({nome: dados}, ensure_ascii=False), "utf-8")

    def roda(self, *args, **mais):
        self.grava(**mais)
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            proximo.main(["--dados", str(self.pasta), *args], HOJE)
        return s.getvalue()

    def lista(self, *args, **mais):
        return json.loads(self.roda("--json", *args, **mais))

    def com_diario(self, *linhas, **mais):
        """As tarefas de fora de casa com um diário de buscas."""
        self.grava(**mais)
        diario = [{**dict.fromkeys(buscas.COLUNAS, ""), "como": "imagem", "li": "tudo", **x} for x in linhas]
        r = faltam.da_arvore(self.pasta, (), diario, HOJE)
        a = faltam.Arvore(self.pasta, HOJE)
        tarefas = proximo.fora_de_casa(a, r["papeis"])
        return a, r["papeis"], tarefas


class Ordem(Base):
    def test_o_passo_fraco_com_mais_gente_acima_vem_primeiro(self):
        r = self.lista()
        self.assertIn("nascimento de Bento Jatobá", r[0]["faca"])  # confirma o Simão, que tem dois acima, e diz os avós
        self.assertEqual(r[0]["dependem"], 2)
        self.assertEqual([x["valor"] for x in r], sorted((x["valor"] for x in r), reverse=True))

    def test_o_que_esta_em_casa_vem_antes(self):
        r = self.lista(docs=[papel("Casamento de Bento", "casamento", {"o noivo": 4, "a noiva": 5, "pai do noivo": 8}, 1925)])
        self.assertEqual((r[0]["tipo"], r[0]["faca"]), ("casa", "Confira o nível: Simão Jatobá, pai de Bento Jatobá"))
        self.assertFalse(any("Simão Jatobá" in x["porque"] for x in r[1:]))  # a dúvida já tem quem resolva

    def test_dois_papeis_da_mesma_duvida_nao_aparecem_juntos(self):
        sem_nome_novo = [x for x in FAMILIA if x["pos"] != 5] + [gente(p, f"Raul Cedro{p}", 1810, 1880) for p in (18, 19, 32, 33, 34, 35, 36, 37, 38, 39)]
        r = self.lista(pessoas=sem_nome_novo, docs=[])
        self.assertEqual(sum("confirmar Simão" in x["porque"] for x in r), 1)

    def test_pai_que_ja_esta_no_papel(self):
        r = self.lista("--em-casa", docs=[papel("Batismo de Rita", "batismo", {"a batizada": 5, "pai": "Tomé Curió"}, 1905), papel("Índice de Joana", "batismo", {"a batizada": 9, "mãe": "Olívia Ipê"}, 1875, "resumo")])
        self.assertEqual([x["faca"] for x in r], ["Ponha na árvore: pai de Rita Curió", "Abra a imagem e ponha na árvore: mãe de Joana Ipê"])

    def test_sobra_lugar_para_procurar(self):
        fracos = [{**x, "nivel": "provavel"} if x["pos"] in (9, 16, 17) else x for x in FAMILIA]
        docs = [papel("Casamento de Bento", "casamento", {"o noivo": 4, "a noiva": 5, "pai do noivo": 8, "mãe do noivo": 9}, 1925), papel("Batismo de Simão", "batismo", {"o batizado": 8, "pai": 16, "mãe": 17}, 1870)]
        r = self.lista(pessoas=fracos, docs=docs)
        self.assertEqual(sum(x["tipo"] == "casa" for x in r), 3)
        t = self.roda(pessoas=fracos, docs=docs)
        self.assertIn("Há mais 1 coisa para resolver sem sair de casa", t)
        self.assertEqual(len(self.lista("--em-casa", pessoas=fracos, docs=docs)), 4)

    def test_acima_de_passo_fraco_espera(self):
        self.grava()
        a = faltam.Arvore(self.pasta, HOJE)
        t = {"tipo": "nunca", "ganho": {32: 1}, "antes": None}
        self.assertGreater(proximo.valor(t), proximo.valor({**t, "antes": 8}))
        x = next(x for x in proximo.fora_de_casa(a, faltam.da_arvore(self.pasta, hoje=HOJE)["papeis"]) if "Gaspar" in x["titulo"])
        self.assertEqual(x["antes"], 8)


class Diario(Base):
    def test_onde_ja_deu_zero_vai_para_o_fim(self):
        zero = {"onde": "FamilySearch, registros", "lugar": "Vila do Ipê", "anos": "1900", "procurei": "Bento Jatobá, nascimento", "resultado": "não achei"}
        a, papeis, tarefas = self.com_diario(zero)
        r = proximo.escolhe(tarefas, 99)
        self.assertNotIn("nascimento de Bento", r[0]["titulo"])
        t = next(x for x in tarefas if "nascimento de Bento" in x["titulo"])
        self.assertEqual(t["tipo"], "zero")
        x = proximo.pronto(a, {**t, "decide": list(t["ganho"]), "valor": 1}, papeis)
        self.assertNotIn("search/record", x["abra"])  # outro site, e não o que já deu zero
        self.assertIn("22-pessoa-travou-lados", "\n".join(proximo.mostra("Família", [x], 0)))

    def test_busca_pela_metade_diz_onde_parou(self):
        _, _, tarefas = self.com_diario({"onde": "FamilySearch, filme 004700000", "anos": "1900", "procurei": "Bento Jatobá, nascimento", "falta": "imagens 31 a 50", "resultado": "não achei"})
        t = next(x for x in tarefas if "nascimento de Bento" in x["titulo"])
        self.assertEqual(t["tipo"], "metade")
        self.assertIn("31 a 50", t["papel"]["frase"])


class Saida(Base):
    def test_no_mesmo_livro(self):
        irmas = [*FAMILIA, gente(10, "Tomé Curió", 1872, 1935), gente(11, "Olívia Angico", 1874, 1950)]
        _, papeis, _ = self.com_diario(pessoas=irmas)
        r = proximo.no_mesmo_livro(next(x for x in papeis if x["titulo"] == "Batismo de Tomé Curió"), papeis)
        self.assertEqual(sorted(r), ["Batismo de Joana Ipê (1875)", "Batismo de Olívia Angico (1874)", "Batismo de Simão Jatobá (1870)"])  # o do Bento, de 1900, é outro livro

    def test_gente_viva_nao_aparece(self):
        t = self.roda("--quantos", "50", docs=[papel("Nascimento de Zico Ximbica", "nascimento", {"o registrado": 2, "pai": 4}, 1950)])
        self.assertNotIn("Ximbica", t)

    def test_uma_pessoa(self):
        r = self.lista("--pessoa", "Rita Curió")
        self.assertTrue(r and all("Rita" in x["faca"] for x in r), r)
        with self.assertRaises(SystemExit):
            self.roda("--pessoa", "Zelda Ximbica")

    def test_o_mesmo_ganho_do_faltam(self):
        """As duas contas têm de andar juntas."""
        self.grava()
        a = faltam.Arvore(self.pasta, HOJE)
        for i in faltam.da_arvore(self.pasta, hoje=HOJE)["papeis"]:
            self.assertEqual(sum(proximo.ganho(a, i).values()), i["peso"], i["titulo"])

    def test_nada_para_fazer(self):
        self.assertIn("nada para fazer agora", self.roda(pessoas=VIVOS))

    def test_a_familia_do_exemplo(self):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            proximo.main(["--dados", str(CASA / "exemplo" / "arvore" / "dados")], HOJE)
        self.assertTrue(s.getvalue().split("\n")[2].startswith("1. Confira o nível: Evaristo Sabiá"))


if __name__ == "__main__":
    unittest.main()
