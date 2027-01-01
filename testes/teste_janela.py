"""janela.py: em que anos procurar o nascimento e a morte. As famílias são inventadas."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import janela  # noqa: E402

HOJE = 2026


def gente(pos, nome, nasc=None, morte=None, **mais):
    def bloco(x):
        texto, lugar = x if isinstance(x, tuple) else (x, None)
        return {"texto": str(texto), "ano": int(str(texto)[-4:]), "lugar": lugar} if texto else None
    return {"pos": pos, "nome": nome, "nivel": "provado", "nasc": bloco(nasc), "morte": bloco(morte), **mais}


VIVOS = [gente(1, "Zelda Ximbica", vivo=True), gente(2, "Zeno Ximbica", 1960, vivo=True), gente(3, "Zilá Ximbica", 1962, vivo=True)]


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)

    def grava(self, *pessoas, **familia):
        lugares = [{"slug": "ipe", "nome": "Vila do Ipê", "regiao": "Bahia"}, {"slug": "cedro", "nome": "Cedro", "regiao": "Minas Gerais"}, {"slug": "porto", "nome": "Porto", "regiao": "Portugal"}]
        for nome, dados in (("pessoas", {"pessoas": [*VIVOS, *pessoas]}), ("documentos", {"documentos": []}), ("lugares", {"lugares": lugares}), ("familia", familia)):
            (self.pasta / f"{nome}.json").write_text(json.dumps(dados, ensure_ascii=False), "utf-8")

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            janela.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Janela(Base):
    def test_os_filhos_e_a_morte_fecham_o_periodo(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(8, "Simão Jatobá", None, 1901), gente(9, "Rita Curió", None, 1920))
        s = self.roda("--pessoa", "Rita Curió")
        self.assertRegex(s, r"Rita Curió nasceu entre 1828 e 1868")
        self.assertIn("não antes de 1828", s)
        self.assertIn("não depois de 1868", s)
        self.assertIn("e não uma data", s)

    def test_a_lista_vem_do_mais_curto_ao_mais_longo(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(5, "Olívia Imbuia", 1885, 1960), gente(9, "Rita Curió", None, 1920), gente(10, "Gaspar Imbuia"))
        s = self.roda()
        self.assertLess(s.index("Rita Curió"), s.index("Gaspar Imbuia"))
        self.assertNotIn("Bento Jatobá nasceu", s, "quem já tem a data certa não entra")

    def test_pistas_que_nao_cabem_juntas_viram_aviso(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(9, "Rita Curió", None, 1870))
        s = self.roda("--pessoa", "Rita Curió")
        self.assertRegex(s, "não cabem|não combinam|não fecha")

    def test_nome_que_nao_existe(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950))
        with self.assertRaises(SystemExit):
            self.roda("--pessoa", "Quirino")

    def test_morreu_antes_de_nao_diz_desde_quando(self):
        self.grava(gente(4, "Bento Jatobá", 1885, 1950), gente(8, "Simão Jatobá", anos="cerca de 1859, morreu antes de 1921"))
        s = self.roda("--pessoa", "Simão Jatobá")
        self.assertIn("nasceu entre 1854 e 1864", s)
        self.assertIn("morreu entre 1884 e 1921", s, "o filho de 1885 dá o começo, e não 1916")
        self.assertIn('não depois de 1921: a ficha diz "morreu antes de 1921"', s)

    def test_o_em_duvida_do_nascimento_nao_mexe_na_morte(self):
        self.grava(gente(4, "Bento Jatobá", 1885, 1950), gente(8, "Simão Jatobá", anos="entre 1850 e 1860, morreu em 1901"))
        s = self.roda("--pessoa", "Simão Jatobá")
        self.assertIn("nasceu entre 1850 e 1860", s)
        self.assertIn("morreu em 1901", s)

    def test_filho_com_data_em_duvida_nao_vira_briga(self):
        self.grava(gente(4, "Bento Jatobá", "cerca de 1880", 1950), gente(9, "Rita Curió", None, 1878))
        s = self.roda("--pessoa", "Rita Curió")
        self.assertNotIn("não cabem juntas", s)
        self.assertIn("nasceu entre 1823 e 1866", s)

    def test_o_papel_de_obito_fecha_a_morte(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950), gente(9, "Rita Curió"))
        papel = {"slug": "o", "titulo": "Óbito de 1901", "tipo": "óbito", "ano": 1901, "papeis": [{"pos": 9, "papel": "a falecida"}]}
        (self.pasta / "documentos.json").write_text(json.dumps({"documentos": [papel]}), "utf-8")
        self.assertIn("Rita Curió morreu entre 1900 e 1901", self.roda("--pessoa", "Rita Curió"))

    def test_o_herdeiro_e_a_viuva_nao_sao_o_finado(self):
        self.grava(gente(4, "Bento Jatobá", 1880), gente(8, "Simão Jatobá"), gente(9, "Rita Curió"))
        for tipo, ano, pos, nome, papel, morte in (
            ("inventário", 1901, 4, "Bento Jatobá", "filho do inventariado", "entre 1880 e 1985"),
            ("escritura", 1905, 9, "Rita Curió", "viúva do finado Simão", "entre 1905 e 1973"),
            ("escritura", 1905, 9, "Rita Curió", "viúva do já falecido Simão", "entre 1905 e 1973"),
            ("inventário", 1901, 8, "Simão Jatobá", "o inventariado", "entre 1879 e 1901"),
            ("casamento", 1890, 9, "Rita Curió", "mãe, já falecida", "entre 1880 e 1890"),
        ):
            with self.subTest(papel):
                doc = {"slug": "d", "titulo": f"Papel de {ano}", "tipo": tipo, "ano": ano, "papeis": [{"pos": pos, "papel": papel}]}
                (self.pasta / "documentos.json").write_text(json.dumps({"documentos": [doc]}), "utf-8")
                self.assertIn(f"{nome} morreu {morte}", self.roda("--pessoa", nome))


if __name__ == "__main__":
    unittest.main()
