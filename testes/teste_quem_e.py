"""quem_e.py: as fotos sem nome. As famílias são inventadas."""
import base64
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import arquivos  # noqa: E402
import quem_e  # noqa: E402

JPG = b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00" + b"\0" * 20 + b"\xff\xd9"
RESPOSTA = """Respostas de Tia Iara, em 30/12/2026

Foto: fotos/a.jpg
1. Rita Curió [30% da esquerda, 40% do alto]
2. não sei [70% da esquerda, 40% do alto]
Onde e quando: na praça do Ipê, 1950

Foto: ../../fora.jpg
1. Quirino
"""


class QuemE(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.casa = Path(t.name) / "minha-familia"
        (self.casa / "fotos").mkdir(parents=True)
        for n in "abc":
            (self.casa / f"fotos/{n}.jpg").write_bytes(JPG + n.encode())
        (self.casa / "fotos/c.txt").write_text("Quem é: Bento", "utf-8")
        arquivos.gravar(self.casa, [{**dict.fromkeys(arquivos.COLUNAS, ""), "arquivo": f"fotos/{n}.jpg", "pessoas": p} for n, p in (("a", ""), ("b", "Bento Jatobá"))])

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            quem_e.main([*args, "--casa", str(self.casa)])
        return s.getvalue()

    def na_pagina(self):
        s = (self.casa / "quem-e.html").read_text("utf-8")
        return {x["nome"]: base64.b64decode(x["src"].split(",")[1]) for x in json.loads(re.search(r'id="fotos">(.*?)</script>', s, re.S)[1])}

    def test_foto_da_entrada_nao_entra_sozinha(self):
        (self.casa / "entrada").mkdir()
        (self.casa / "entrada/rg-da-zelda.jpg").write_bytes(JPG)
        self.assertNotIn("rg-da-zelda", self.roda())
        self.assertEqual(list(self.na_pagina()), ["fotos/a.jpg"])
        self.assertIn("  entrada/rg-da-zelda.jpg\n", self.roda("entrada"), "só quando a pessoa pede a pasta")

    def test_diz_quais_fotos_entraram_e_deixa_tirar(self):
        (self.casa / "fotos/d.jpg").write_bytes(JPG + b"d")
        s = self.roda()
        self.assertIn("  fotos/a.jpg\n  fotos/d.jpg\n", s)
        self.assertIn("gente viva", s)
        self.assertNotIn("fotos/d.jpg", self.roda("--tirar", "d.jpg"))
        self.assertEqual(list(self.na_pagina()), ["fotos/a.jpg"])
        antes = (self.casa / "quem-e.html").read_bytes()
        for errado in (["--tirar", "z.jpg"], ["--tirar", "a.jpg", "--tirar", "fotos/d.jpg"]):
            with self.subTest(errado), self.assertRaises(SystemExit):
                self.roda(*errado)
        self.assertEqual((self.casa / "quem-e.html").read_bytes(), antes)

    def test_avisa_do_iphone(self):
        self.assertIn("iPhone", self.roda())
        s = (self.casa / "quem-e.html").read_text("utf-8")
        corpo = s[s.index("<body>"):]
        self.assertLess(corpo.index("No iPhone e no iPad"), corpo.index("<main>"))
        # sem o navegador rodar nada, só o aviso aparece. Rodou inteiro, o aviso some
        self.assertIn("html:not([data-js]) body>:not(.semjs),[data-js] .semjs{display:none!important}", s)
        self.assertIn("dataset.js = 'pronta'", s)
        self.assertIn("iPhone", (CASA / "metodos/17-fotos.md").read_text("utf-8"))

    def test_foto_vai_sem_o_lugar_que_o_celular_grava(self):
        gps = b"Exif\0\0MM GPS -12.97 -38.50"
        (self.casa / "fotos/a.jpg").write_bytes(JPG[:20] + b"\xff\xe1" + (len(gps) + 2).to_bytes(2, "big") + gps + b"\xff\xda\x00\x02foto\xff\xd9")
        self.roda()
        foto = self.na_pagina()["fotos/a.jpg"]
        self.assertIn(b"foto", foto)
        self.assertNotIn(b"GPS", foto)

    def test_resposta_sem_certeza_nao_vira_nome(self):
        r = self.casa.parent / "respostas.txt"
        duvidas = ["não lembro", "Nao me lembro", "sei lá", "nem sei", "acho que é a Luzia", "Rita?", "Rita? ou a irmã", "ninguém conhece", "desconhecido"]
        r.write_text("Respostas de Tia Iara, em 30/12/2026\n\nFoto: fotos/a.jpg\n" + "\n".join(f"{n}. {x}" for n, x in enumerate([*duvidas, "Nenzinha", "Nem do Ipê"], 1)), "utf-8")
        self.roda("trazer", str(r))
        self.assertEqual({x["arquivo"]: x["pessoas"] for x in arquivos.ler(self.casa)}["fotos/a.jpg"], "Nenzinha|Nem do Ipê")
        self.assertIn("não lembro", (self.casa / "fotos/a.txt").read_text("utf-8"), "o que ela disse fica escrito")

    def test_so_entra_foto_sem_ninguem(self):
        self.assertIn("1 foto em", self.roda())
        s = (self.casa / "quem-e.html").read_text("utf-8")
        self.assertIn('"fotos/a.jpg"', s)
        self.assertNotRegex(s, r"fotos/[bc]\.jpg")
        self.assertNotRegex(s, r'(?:src|href)="https?:|fetch\(|XMLHttpRequest')

    def test_pasta_de_fora_nao_vale(self):
        with self.assertRaises(SystemExit):
            self.roda("..")

    def test_a_resposta_volta_para_o_lado_da_foto(self):
        r = self.casa.parent / "respostas.txt"
        r.write_text(RESPOSTA, "utf-8")
        s = self.roda("trazer", str(r))
        self.assertIn("Não achei ../../fora.jpg", s)
        texto = (self.casa / "fotos/a.txt").read_text("utf-8")
        self.assertIn("segundo Tia Iara, em 30/12/2026", texto)
        self.assertIn("na praça do Ipê", texto)
        self.assertEqual({x["arquivo"]: x["pessoas"] for x in arquivos.ler(self.casa)}["fotos/a.jpg"], "Rita Curió", '"não sei" não é nome')
        self.assertFalse((self.casa.parent.parent / "fora.txt").exists())

    def test_trazer_duas_vezes_nao_repete_e_outra_pessoa_soma(self):
        r = self.casa.parent / "respostas.txt"
        for texto in (RESPOSTA, RESPOSTA, RESPOSTA.replace("Tia Iara", "Davi")):
            r.write_text(texto, "utf-8")
            self.roda("trazer", str(r))
        self.assertEqual((self.casa / "fotos/a.txt").read_text("utf-8").count("Quem é, segundo"), 2)

    def test_arquivo_sem_resposta(self):
        r = self.casa.parent / "respostas.txt"
        r.write_text("oi, tudo bem?", "utf-8")
        with self.assertRaises(SystemExit):
            self.roda("trazer", str(r))


if __name__ == "__main__":
    unittest.main()
