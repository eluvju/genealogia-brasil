"""livro.py: a árvore como livro para imprimir."""
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import livro  # noqa: E402

EXEMPLO = CASA / "exemplo" / "arvore"


class LivroDaFamilia(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)
        self.vivos = [p["nome"] for p in json.loads((EXEMPLO / "dados" / "pessoas.json").read_text("utf-8"))["pessoas"] if p.get("vivo")]

    def roda(self, *args, dados=EXEMPLO / "dados"):
        saida = self.pasta / "livro.html"
        with contextlib.redirect_stdout(io.StringIO()):
            livro.main(["--dados", str(dados), "--saida", str(saida), *args], 2026)
        return saida.read_text("utf-8")

    def test_tem_as_partes_e_nao_busca_nada_fora(self):
        s = self.roda("--titulo", "Os Jatobá do Ipê", "--autor", "Contado por Rita")
        for x in ("Os Jatobá do Ipê", "Contado por Rita", "Joaquim Jequitibá", "@page", "Imprimir"):
            self.assertIn(x, s)
        self.assertNotRegex(s, r'<(?:script|img|link)[^>]+(?:src|href)="https?:')

    def test_sem_vivos_nao_tem_o_nome_deles(self):
        self.assertTrue(self.vivos)
        s = self.roda("--sem-vivos")
        for nome in self.vivos:
            self.assertNotIn(nome, s)
        self.assertIn("Pessoa viva", s)

    def test_dado_de_vivo_nao_entra_e_texto_sai_escapado(self):
        dados = self.pasta / "dados"
        dados.mkdir()
        (dados / "pessoas.json").write_text(json.dumps({"pessoas": [
            {"pos": 1, "nome": "Zelda Ximbica", "vivo": True, "nasc": {"texto": "12/03/1990, em Cedro", "ano": 1990}, "nota": "segredo"},
            {"pos": 2, "nome": "Bento <b>Jatobá</b>", "nivel": "provado", "nasc": {"texto": "1890", "ano": 1890}, "morte": {"texto": "1950", "ano": 1950}}]}, ensure_ascii=False), "utf-8")
        s = self.roda(dados=dados)
        self.assertIn("Zelda Ximbica", s)
        self.assertNotRegex(s, "12/03/1990|segredo")
        self.assertNotIn("<b>Jatobá", s)

    def test_nao_muda_os_dados(self):
        copia = self.pasta / "dados"
        shutil.copytree(EXEMPLO / "dados", copia)
        antes = {p.name: p.read_bytes() for p in copia.iterdir()}
        self.roda(dados=copia)
        self.assertEqual(antes, {p.name: p.read_bytes() for p in copia.iterdir()})


if __name__ == "__main__":
    unittest.main()
