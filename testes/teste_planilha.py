"""planilha.py: a árvore a partir do Excel. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import planilha  # noqa: E402

CSV = """nome;sexo;nascimento;lugar de nascimento;casamento;morte;pai;mãe;cônjuge;obs
Zelda Ximbica;F;12/03/1990;Ipê;;;Zeno Ximbica;Zilá Ximbica;;segredo
Zeno Ximbica;M;1950;;;;Bento Jatobá;Rita Curió;;
Bento Jatobá;M;12 de março de 1890;Vila do Ipê;5/2/1912;1950?;Simão Jatobá;;Rita Curió;Tropeiro
Rita Curió;F;cerca de 1895;;;sim;Lucas Curió;Anna;;
Pedro Jatobá;M;ontem;;;;Simão Jatobá;;;
"""


class Planilha(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)
        self.tabela = self.pasta / "familia.csv"
        self.tabela.write_text(CSV, "utf-8")
        self.dados = self.pasta / "dados"

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            planilha.main([*map(str, args), "--dados", str(self.dados)], hoje=2026)
        return s.getvalue()

    def test_ver_nao_grava_e_mostra_a_linha(self):
        s = self.roda("ver", self.tabela)
        self.assertIn("pai: Bento Jatobá (nasceu 12/03/1890", s)
        self.assertIn("mãe: Anna", s)
        self.assertIn("Fora da linha direta: Pedro Jatobá", s)
        self.assertIn('não entendi bem a data de nascimento "ontem"', s)
        self.assertFalse(self.dados.exists())

    def test_quem_pode_estar_vivo_entra_so_com_o_nome(self):
        s = self.roda("ver", self.tabela)
        self.assertNotRegex(s, "1990|segredo")
        self.roda("montar", self.tabela)
        texto = (self.dados / "pessoas.json").read_text("utf-8")
        self.assertNotRegex(texto, "1990|segredo")

    def test_montar_da_a_posicao_certa(self):
        self.roda("montar", self.tabela)
        por = {p["pos"]: p for p in json.loads((self.dados / "pessoas.json").read_text("utf-8"))["pessoas"]}
        self.assertEqual([por[n]["nome"] for n in (1, 2, 3, 4, 5, 8, 10, 11)], ["Zelda Ximbica", "Zeno Ximbica", "Zilá Ximbica", "Bento Jatobá", "Rita Curió", "Simão Jatobá", "Lucas Curió", "Anna"])
        self.assertEqual(por[4]["nasc"]["ano"], 1890)

    def test_nao_grava_por_cima_de_uma_arvore(self):
        self.roda("montar", self.tabela)
        antes = (self.dados / "pessoas.json").read_bytes()
        with self.assertRaises(SystemExit):
            self.roda("montar", self.tabela)
        self.assertEqual((self.dados / "pessoas.json").read_bytes(), antes)

    def test_ano_solto_ou_dia_de_1904(self):
        self.assertEqual(planilha.data_ged("1597 ou 15/05/1904"), ("15 MAY 1904", False))
        self.assertEqual(planilha.data_ged("1880 ou 22/02/1905"), ("1880", False))

    def test_duas_avos_com_o_mesmo_nome_avisa(self):
        self.tabela.write_text("nome;sexo;nascimento;morte;pai;mãe\nBento Jatobá;M;1850;1900;Simão Jatobá;Maria de Jesus\nRita Curió;F;1855;1910;Lucas Curió;Maria de Jesus\n", "utf-8")
        self.assertIn("São duas?", self.roda("ver", self.tabela, "--raiz", "Bento Jatobá"))

    def test_outra_raiz(self):
        self.assertTrue(self.roda("ver", self.tabela, "--raiz", "Bento Jatobá").startswith("Bento Jatobá"))
        with self.assertRaises(SystemExit):
            self.roda("ver", self.tabela, "--raiz", "Quirino")

    def test_o_modelo_abre_como_planilha_e_volta(self):
        x = self.pasta / "modelo.xlsx"
        self.roda("modelo", x)
        with zipfile.ZipFile(x) as z:
            self.assertIsNone(z.testzip())
            self.assertIn("xl/workbook.xml", z.namelist())
        self.assertTrue(planilha.ler_xlsx(x))
        with self.assertRaises(SystemExit):
            self.roda("modelo", x)


if __name__ == "__main__":
    unittest.main()
