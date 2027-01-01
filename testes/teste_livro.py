"""livro.py: a árvore como livro para imprimir."""
import base64
import contextlib
import io
import json
import os
import re
import shutil
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import livro  # noqa: E402



def png(l, a):
    """Uma foto cheia de detalhe, que pesa, sem depender de nada instalado."""
    pedaco = lambda k, b: struct.pack(">I", len(b)) + k + b + struct.pack(">I", zlib.crc32(k + b))
    return b"\x89PNG\r\n\x1a\n" + pedaco(b"IHDR", struct.pack(">2I5B", l, a, 8, 2, 0, 0, 0)) + pedaco(b"IDAT", zlib.compress(b"".join(b"\0" + os.urandom(3 * l) for _ in range(a)))) + pedaco(b"IEND", b"")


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

    def com_foto(self, *args):
        """Um livro com uma foto de 900 por 600. Devolve (o que ele disse, a foto que entrou)."""
        for p in ("dados", "fotos"):
            (self.pasta / p).mkdir(exist_ok=True)
        (self.pasta / "fotos" / "óbito do Bento.png").write_bytes(png(900, 600))
        (self.pasta / "dados" / "pessoas.json").write_text(json.dumps({"pessoas": [{"pos": 1, "nome": "Bento Jatobá", "nivel": "provado", "nasc": {"texto": "1850", "ano": 1850}, "morte": {"texto": "1910", "ano": 1910}}]}), "utf-8")
        (self.pasta / "dados" / "documentos.json").write_text(json.dumps({"documentos": [{"slug": "obito", "titulo": "Óbito", "ano": 1910, "foto": "óbito do Bento.png", "papeis": [{"pos": 1, "papel": "falecido"}]}]}), "utf-8")
        disse = io.StringIO()
        with contextlib.redirect_stdout(disse):
            livro.main(["--dados", str(self.pasta / "dados"), "--saida", str(self.pasta / "livro.html"), *args], 2026)
        achou = re.findall(r'src="data:(image/\w+);base64,([^"]+)"', (self.pasta / "livro.html").read_text("utf-8"))
        self.assertEqual(len(achou), 1)
        return disse.getvalue(), achou[0][0], base64.b64decode(achou[0][1])

    def test_diz_o_tamanho_e_so_reclama_se_pesar(self):
        disse, tipo, _ = self.com_foto()
        self.assertRegex(disse, r"Tamanho: \d+,\d MB\.")
        self.assertNotIn("--fotos-max", disse)
        self.assertEqual(tipo, "image/png")
        with mock.patch.object(livro, "PESADO", 1000), mock.patch.object(livro.monta, "redimensionador", lambda: "ffmpeg"):
            self.assertIn("--fotos-max 1100", self.com_foto()[0])

    def test_sem_programa_para_encolher_avisa_e_faz_o_livro(self):
        with mock.patch.object(livro.monta, "redimensionador", lambda: None):
            disse, tipo, _ = self.com_foto("--fotos-max", "300")
        self.assertIn("não achei programa para encolher", disse)
        self.assertEqual(tipo, "image/png")

    def test_fotos_max_que_nao_e_tamanho(self):
        for x in ("0", "-5", "grande", "99999"):
            with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                livro.main(["--fotos-max", x])

    def test_fotos_max_encolhe_a_copia_e_nao_a_foto(self):
        programas = [x for x in {livro.monta.redimensionador(), "powershell" if sys.platform == "win32" else None} if x]
        if not programas:
            self.skipTest("nenhum programa de fotos neste computador")
        for prog in programas:
            with self.subTest(prog), mock.patch.object(livro.monta, "redimensionador", lambda: prog):
                _, tipo, foto = self.com_foto("--fotos-max", "300")
                self.assertEqual(tipo, "image/jpeg")
                i = 2  # anda pelos pedaços do JPEG até o que diz o tamanho
                while foto[i + 1] not in (0xC0, 0xC1, 0xC2):
                    i += 2 + int.from_bytes(foto[i + 2:i + 4], "big")
                self.assertEqual(struct.unpack(">2H", foto[i + 5:i + 9]), (200, 300))
                self.assertGreater((self.pasta / "fotos" / "óbito do Bento.png").stat().st_size, 1_000_000)


if __name__ == "__main__":
    unittest.main()
