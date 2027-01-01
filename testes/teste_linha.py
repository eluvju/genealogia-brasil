"""linha.py: os papéis e as grafias da linha direta. A família é inventada."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import linha  # noqa: E402

HOJE = 2026


def gente(pos, nome, anos="", nivel="provado", **mais):
    return {"pos": pos, "nome": nome, "anos": anos, "nivel": nivel, **mais}


def papel(slug, tipo, ano, papeis, transcricao=None, **mais):
    return {"slug": slug, "titulo": slug.replace("-", " ").capitalize(), "tipo": tipo, "ano": ano, "lido": "foto", "transcricao": transcricao,
            "papeis": [{"papel": k, **({"pos": v} if isinstance(v, int) else {"nome": v})} for k, v in papeis.items()], **mais}


FAMILIA = [gente(1, "Clara Jatobá", vivo=True), gente(2, "Davi Jatobá", "1950", vivo=True), gente(4, "Bento Jatobá", "1880 a 1950", sexo="M"), gente(5, "Rita Curió", "1885 a 1960", sexo="F"),
           gente(8, "Simão Jatobá", "1850 a 1910", "provavel", sexo="M"), gente(9, "Joana Bem-te-vi", "1855 a 1920", sexo="F")]
CASOU = papel("casamento de bento e rita", "casamento", 1905, {"noivo": 4, "noiva": 5, "pai do noivo": 8}, "Casaram Bento Jatubá, filho de Simão Jatobá, e Rita Curió, filha de Gaspar Curió.")


class Grafia(unittest.TestCase):
    def test_o_que_muda(self):
        for escrito, nome, muda in (("Bento Jatobá", "Bento Jatobá", ""), ("BENTO JATOBA", "Bento Jatobá", ""), ("Dona Rita de Curió", "Rita Curió", ""), ("Bento Jatubá", "Bento Jatobá", "Jatuba no lugar de Jatoba"),
                                    ("Rita Curió", "Rita Sabiá Curió", "sem Sabia"), ("Rita Curió Jatobá", "Rita Curió", "Jatoba a mais"), ("Curió Rita", "Rita Curió", "em outra ordem"), ("M.el Jatobá", "Manuel Jatobá", "")):
            with self.subTest(escrito):
                self.assertEqual(linha.diferenca(escrito, nome), muda)

    def test_mostra_como_esta_no_papel_com_acento(self):
        self.assertEqual(linha.como_esta("Casaram Bento Jatubá, filho de Simão", "Bento Jatuba"), "Bento Jatubá")


class Linha(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)

    def roda(self, ate, *args, pessoas=FAMILIA, docs=(CASOU,)):
        (self.pasta / "pessoas.json").write_text(json.dumps({"pessoas": pessoas}, ensure_ascii=False), "utf-8")
        (self.pasta / "documentos.json").write_text(json.dumps({"documentos": list(docs)}, ensure_ascii=False), "utf-8")
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            linha.main([ate, "--dados", str(self.pasta), *args], HOJE)
        return s.getvalue()

    def test_avisa_do_papel_que_nao_diz_o_que_a_pessoa_e(self):
        solto = papel("registro guardado", "casamento", 1905, {"citado": 4})
        t = self.roda("Simão Jatobá", docs=(solto,))
        self.assertIn("1 papel guardado cita esta pessoa sem dizer o que ela é nele", t)
        self.assertNotIn("sem dizer o que ela é", self.roda("Simão Jatobá"))

    def test_a_linha_so_tem_quem_esta_no_caminho(self):
        t = self.roda("Simão Jatobá")
        self.assertIn("LINHA ATÉ Simão Jatobá: 4 pessoas", t)
        self.assertNotIn("Joana", t)

    def test_nome_diferente_aparece_com_o_papel(self):
        t = self.roda("Simão Jatobá")
        self.assertIn("\"Bento Jatubá\" em Casamento de bento e rita (1905) (lido na imagem): Jatuba no lugar de Jatoba", t)
        self.assertIn("e 1 nome está escrito de outro jeito", t)

    def test_nome_igual_nao_vira_diferenca(self):
        self.assertIn("e nenhum nome diferente apareceu", self.roda("Rita Curió"))

    def test_gente_viva_nao_aparece(self):
        for args in ((), ("--tabela",)):
            t = self.roda("Simão Jatobá", *args)
            self.assertNotIn("Clara", t)
            self.assertNotIn("Davi", t)

    def test_filho_vivo_com_o_nome_do_pai_nao_vira_grafia(self):
        familia = [gente(1, "Clara Jatobá", vivo=True), gente(2, "Bento Curió Jatobá", "1950", sexo="M", vivo=True), *FAMILIA[2:]]
        nasceu = papel("nascimento", "nascimento", 1950, {"registrado": 2, "pai": 4}, "Nasceu Bento Curió Jatobá, filho de Bento Jatobá.")
        for args in ((), ("--tabela",)):
            t = self.roda("Bento Jatobá", *args, pessoas=familia, docs=(CASOU, nasceu))
            self.assertNotIn("Bento Curió", t)
            self.assertIn("Jatubá", t)

    def test_o_casamento_conta_para_os_dois(self):
        for nome in ("Bento Jatobá", "Rita Curió"):
            self.assertIn("casamento em casa", self.roda(nome))

    def test_passo_fraco_avisa_antes_de_gastar(self):
        self.assertIn("o passo até aqui é só provável", self.roda("Simão Jatobá"))

    def test_sem_transcricao_nao_diz_que_o_nome_e_igual(self):
        t = self.roda("Rita Curió", docs=[{**CASOU, "transcricao": None}])
        self.assertIn("não deu para comparar", t)
        self.assertNotIn("igual ao da ficha", t)

    def test_buraco_no_meio(self):
        self.assertIn("FALTA UMA PESSOA. A posição 4", self.roda("Simão Jatobá", pessoas=[x for x in FAMILIA if x["pos"] != 4], docs=()))

    def test_grafia_ja_anotada_na_ficha(self):
        pessoas = [{**x, "outros_nomes": ["Bento Jatubá"]} if x["pos"] == 4 else x for x in FAMILIA]
        self.assertIn("A ficha já anota também: Bento Jatubá", self.roda("Bento Jatobá", pessoas=pessoas))

    def test_tabela(self):
        t = self.roda("Bento Jatobá", "--tabela")
        self.assertIn("| Bento Jatobá | Casamento de bento e rita (1905) | lido na imagem | Bento Jatubá | Jatuba no lugar de Jatoba |", t)
        self.assertEqual({x.count("|") for x in t.strip().split("\n")}, {6})

    def test_nome_que_nao_existe(self):
        for nome in ("Pedro Ipê", "Davi Jatobá"):
            with self.assertRaises(SystemExit):
                self.roda(nome)

    def test_o_exemplo_do_repositorio(self):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            linha.main(["Inácio Jequitibá", "--dados", str(CASA / "exemplo" / "arvore" / "dados")], HOJE)
        self.assertIn("Ignacio Jequitibá", s.getvalue())


if __name__ == "__main__":
    unittest.main()
