"""aniversarios.py: as datas dos próximos dias e a agenda. As famílias são inventadas."""
import contextlib
import datetime
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import aniversarios  # noqa: E402

HOJE = datetime.date(2026, 12, 30)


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
            aniversarios.main([*args, "--dados", str(self.pasta)], HOJE)
        self.assertNotRegex(s.getvalue(), "Zelda|Zeno|Zilá|Ximbica")
        return s.getvalue()


class Datas(Base):
    def casal(self):
        self.grava(gente(4, "Bento Jatobá", "10/01/1877", "20/06/1950", fatos=[{"ano": 1900, "data": "05/01/1900", "texto": "Casa com Rita Curió."}]),
                   gente(5, "Rita Curió", "batizada em 29/02/1880", "antes de 12/05/1960", fatos=[{"ano": 1900, "data": "05/01/1900", "texto": "Casa com Bento Jatobá."}]))

    def test_os_proximos_dias_em_ordem(self):
        self.casal()
        r = self.roda()
        self.assertLess(r.index("5 de janeiro (em 6 dias): 127 anos do casamento de Bento Jatobá e Rita Curió"), r.index("10 de janeiro (em 11 dias): 150 anos do nascimento de Bento Jatobá, em 10/01/1877  <- data redonda"))
        self.assertEqual(r.count("casamento"), 1)
        self.assertNotIn("junho", r)

    def test_29_de_fevereiro_cai_no_28(self):
        self.casal()
        self.assertIn("28 de fevereiro (em 60 dias): 147 anos do batismo de Rita Curió, em 29/02/1880", self.roda("--dias", "60"))

    def test_data_incerta_nao_e_aniversario(self):
        self.casal()
        self.assertNotIn("12 de maio", self.roda("--ano"))

    def test_nada_perto_mostra_a_proxima(self):
        self.casal()
        self.assertIn("Nada nesses dias. A próxima data:\n  5 de janeiro", self.roda("--dias", "2"))

    def test_o_conjuge_vivo_nao_aparece(self):
        self.grava(gente(4, "Bento Jatobá", "10/01/1930", "20/06/1990", fatos=[{"ano": 1955, "data": "05/01/1955", "texto": "Casa com Zenaide Ximbica."}]), gente(5, "Zenaide Ximbica", 1935, vivo=True))
        self.assertIn("casamento de Bento Jatobá, em", self.roda())

    def test_segundo_casamento_nao_leva_o_nome_do_primeiro(self):
        self.grava(gente(4, "Bento Jatobá", "10/01/1880", "20/06/1950", fatos=[{"ano": 1930, "data": "05/01/1930", "texto": "Casa com Clara Ipê."}]), gente(5, "Rita Curió", 1882, 1920))
        self.assertNotIn("Rita", self.roda())

    def test_sem_data_nenhuma_ele_diz(self):
        self.grava(gente(4, "Bento Jatobá", 1880, 1950))
        with self.assertRaises(SystemExit):
            self.roda()


class Agenda(Base):
    def test_grava_um_ics_que_volta_todo_ano(self):
        nome = "Bento, o Velho; " + "Jatobá " * 15
        self.grava(gente(4, nome.strip(), "29/02/1880", 1950))
        saida = self.pasta / "x.ics"
        self.roda("--agenda", str(saida))
        bruto = saida.read_bytes()
        self.assertTrue(all(len(x) <= 75 for x in bruto.split(b"\r\n")))
        texto = bruto.decode("utf-8").replace("\r\n ", "")
        self.assertIn("DTSTART;VALUE=DATE:20270228\r\nRRULE:FREQ=YEARLY", texto)
        self.assertIn("Bento\\, o Velho\\; Jatobá", texto)
        self.assertEqual(texto.count("BEGIN:VEVENT"), texto.count("END:VEVENT"))

    def test_so_grava_ics(self):
        self.grava(gente(4, "Bento Jatobá", "10/01/1877", 1950))
        with self.assertRaises(SystemExit):
            self.roda("--agenda", str(self.pasta / "pessoas.json"))

if __name__ == "__main__":
    unittest.main()
