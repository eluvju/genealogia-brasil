"""descendentes.py: a lista numerada para baixo. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import descendentes  # noqa: E402


class Descendentes(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)
        morto = lambda nome, a, b, **m: {"nome": nome, "nasc": {"texto": str(a), "ano": a}, "morte": {"texto": str(b), "ano": b}, **m}
        pessoas = [{"pos": 1, "nome": "Zelda Ximbica", "vivo": True}, {"pos": 2, "nome": "Zeno Ximbica", "vivo": True, "nasc": {"texto": "1960", "ano": 1960}},
                   {"pos": 4, "nivel": "provado", **morto("Bento Jatobá", 1890, 1950, irmaos=[morto("Luzia Jatobá", 1887, 1960)])},
                   {"pos": 8, "nivel": "provado", **morto("Simão Jatobá", 1860, 1920)}, {"pos": 9, "nivel": "provado", **morto("Rita Curió", 1865, 1930)}]
        (self.pasta / "pessoas.json").write_text(json.dumps({"pessoas": pessoas}, ensure_ascii=False), "utf-8")

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            descendentes.main([*args, "--dados", str(self.pasta)], 2026)
        return s.getvalue()

    def test_numero_na_ordem_do_nascimento(self):
        s = self.roda("Simão Jatobá")
        self.assertRegex(s, r"1\.1 +Luzia Jatobá \(1887 a 1960\)")
        self.assertRegex(s, r"1\.2 +Bento Jatobá")
        self.assertRegex(s, r"1\.2\.1 +Zeno Ximbica")
        self.assertRegex(s, r"1\.2\.1\.1 +Zelda Ximbica")
        self.assertIn("com Rita Curió", s)

    def test_vivo_so_com_o_nome_ou_nem_isso(self):
        self.assertNotIn("1960)\n         1.2.1.1", self.roda("Simão Jatobá"))
        self.assertNotRegex(self.roda("Simão Jatobá"), r"Zeno Ximbica.*1960")
        s = self.roda("Simão Jatobá", "--sem-vivos")
        self.assertNotRegex(s, "Zelda|Zeno|Ximbica")
        self.assertIn("Pessoa viva", s)

    def test_para_na_geracao_pedida(self):
        s = self.roda("Simão Jatobá", "--geracoes", "1")
        self.assertIn("Bento", s)
        self.assertNotIn("Zeno", s)

    def test_resumo_e_tabela(self):
        self.assertRegex(self.roda(), r"4 +Simão Jatobá")
        alvo = self.pasta / "lista.csv"
        self.roda("Simão Jatobá", "--csv", str(alvo))
        self.assertIn("Luzia Jatobá", alvo.read_text("utf-8-sig"))

    def test_nome_que_nao_existe(self):
        with self.assertRaises(SystemExit):
            self.roda("Quirino")


if __name__ == "__main__":
    unittest.main()
