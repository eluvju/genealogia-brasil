import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "ferramentas"))
import pdf_texto  # noqa: E402


class PdfTexto(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)
        self.pdf = self.pasta / "livro.pdf"
        self.pdf.write_bytes(b"%PDF-1.4\n")
        self.img = self.pasta / "certidao.jpg"
        self.img.write_bytes(b"\xff\xd8\xff")
        self.saida = self.pasta / "saida.txt"

    def test_pdftotext_com_intervalo_de_paginas(self):
        chamado = []

        def fake_rodar(cmd, timeout=None):
            chamado.append((cmd, timeout))
            self.saida.write_text("pagina dez texto suficiente " * 5, "utf-8")

        with mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: "/usr/bin/pdftotext" if x == "pdftotext" else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(self.pdf), str(self.saida), "--de", "10", "--ate", "20", "--timeout", "30"])
        self.assertEqual(chamado[0][0][:7], ["pdftotext", "-enc", "UTF-8", "-f", "10", "-l", "20"])
        self.assertEqual(chamado[0][1], 30)

    def test_ocr_imagem_usa_tesseract_fora_do_mac(self):
        chamado = []

        def fake_rodar(cmd, timeout=None):
            chamado.append(cmd)
            self.saida.write_text("Certidão de Bento Jatobá", "utf-8")

        with mock.patch.object(pdf_texto.sys, "platform", "linux"), \
             mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: "/usr/bin/tesseract" if x == "tesseract" else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(self.img), str(self.saida)])
        self.assertEqual(chamado[0][0], "tesseract")
        self.assertIn("-l", chamado[0])
        self.assertIn("por", chamado[0])

    def no_windows(self, args, instalados=("powershell",)):
        chamado = []

        def fake_rodar(cmd, timeout=None):
            chamado.append(cmd)
            self.saida.write_text("Certidão de Bento Jatobá", "utf-8")

        with mock.patch.object(pdf_texto.sys, "platform", "win32"), \
             mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: f"C:/{x}.exe" if x in instalados else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(a) for a in args])
        return chamado[0]

    def test_windows_usa_o_leitor_do_sistema(self):
        cmd = self.no_windows([self.img, self.saida, "--sem-cortar"])
        self.assertEqual(cmd[0], "C:/powershell.exe")
        self.assertTrue(cmd[cmd.index("-File") + 1].endswith("ocr_windows.ps1"))
        self.assertIn("-SemCortar", cmd)
        cmd = self.no_windows([self.pdf, self.saida, "--ocr", "--de", "2", "--ate", "5"])
        self.assertEqual(cmd[-4:], ["-De", "2", "-Ate", "5"])

    def test_windows_com_tesseract_continua_com_ele(self):
        self.assertEqual(self.no_windows([self.img, self.saida], ("powershell", "tesseract"))[0], "tesseract")

    def test_windows_sem_pdftotext_diz_a_saida(self):
        with self.assertRaisesRegex(SystemExit, "--ocr"):
            self.no_windows([self.pdf, self.saida])

    def test_script_do_windows_tem_marca_de_utf8(self):
        # sem ela, o Windows PowerShell lê os acentos do script errado
        self.assertTrue((RAIZ / "ferramentas" / "ocr_windows.ps1").read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_ocr_mac_passa_flags_de_faixa_e_sem_cortar(self):
        chamado = []

        def fake_rodar(cmd, timeout=None):
            chamado.append(cmd)
            self.saida.write_text("texto lido", "utf-8")

        with mock.patch.object(pdf_texto.sys, "platform", "darwin"), \
             mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: "/usr/bin/swift" if x == "swift" else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(self.pdf), str(self.saida), "--ocr", "--rapido", "--sem-cortar", "--de", "2", "--ate", "5"])
        cmd = chamado[0]
        self.assertEqual(cmd[0], "swift")
        for flag in ("rapido", "--sem-cortar", "--de", "2", "--ate", "5"):
            self.assertIn(flag, cmd)

    def test_ocr_pdf_linux_passa_pages_no_ocrmypdf(self):
        chamado = []

        def fake_rodar(cmd, timeout=None):
            chamado.append(cmd)
            self.saida.write_text("texto lido", "utf-8")

        with mock.patch.object(pdf_texto.sys, "platform", "linux"), \
             mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: "/usr/bin/ocrmypdf" if x == "ocrmypdf" else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(self.pdf), str(self.saida), "--ocr", "--de", "3", "--ate", "8"])
        self.assertEqual(chamado[0][0], "ocrmypdf")
        self.assertIn("--pages", chamado[0])
        self.assertIn("3-8", chamado[0])

    def test_recusa_intervalo_invalido(self):
        with self.assertRaises(SystemExit):
            pdf_texto.main([str(self.pdf), str(self.saida), "--de", "10", "--ate", "5"])
        with self.assertRaises(SystemExit):
            pdf_texto.main([str(self.pdf), str(self.saida), "--de", "0"])

    def test_de_grava_marcadores_de_pagina_reais(self):
        import buscar_texto  # noqa: E402

        def fake_rodar(cmd, timeout=None):
            self.saida.write_text("pagina nove texto suficiente " * 4 + "\f" + "pagina dez Bento Jatobá " * 4, "utf-8")

        with mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: "/usr/bin/pdftotext" if x == "pdftotext" else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(self.pdf), str(self.saida), "--de", "9", "--ate", "10"])

        conteudo = self.saida.read_text("utf-8")
        self.assertIn("=== p9\n", conteudo)
        self.assertIn("=== p10\n", conteudo)
        pags = dict(buscar_texto.paginas(conteudo))
        self.assertIn(10, pags)
        self.assertIn("Bento Jatobá", pags[10])

    def test_ocr_pdf_linux_com_de_sem_ate_usa_end(self):
        import buscar_texto  # noqa: E402

        chamado = []
        self.pdf.write_bytes(b"%PDF-1.4\n1 0 obj << /Type /Pages /Count 15 >> endobj\n")

        def fake_rodar(cmd, timeout=None):
            chamado.append(cmd)
            self.saida.write_text(
                "[OCR skipped on page(s) 1-9]\fpagina dez Bento Jatobá\fpagina onze Rita Curió\f[OCR skipped on page(s) 12-15]",
                "utf-8",
            )

        with mock.patch.object(pdf_texto.sys, "platform", "linux"), \
             mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: "/usr/bin/ocrmypdf" if x == "ocrmypdf" else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(self.pdf), str(self.saida), "--ocr", "--de", "10"])
        self.assertIn("--pages", chamado[0])
        self.assertIn("10-15", chamado[0])
        conteudo = self.saida.read_text("utf-8")
        self.assertNotIn("OCR skipped", conteudo)
        self.assertIn("=== p10\n", conteudo)
        self.assertIn("=== p11\n", conteudo)
        pags = dict(buscar_texto.paginas(conteudo))
        self.assertIn("Bento Jatobá", pags[10])
        self.assertIn("Rita Curió", pags[11])

    def test_ocr_pdf_ate_descarta_bloco_final_pulado(self):
        import buscar_texto  # noqa: E402

        def fake_rodar(cmd, timeout=None):
            self.saida.write_text("pagina um\fpagina dois\f[OCR skipped on page(s) 3-10]", "utf-8")

        with mock.patch.object(pdf_texto.sys, "platform", "linux"), \
             mock.patch.object(pdf_texto.shutil, "which", side_effect=lambda x: "/usr/bin/ocrmypdf" if x == "ocrmypdf" else None), \
             mock.patch.object(pdf_texto, "rodar", side_effect=fake_rodar), \
             contextlib.redirect_stdout(io.StringIO()):
            pdf_texto.main([str(self.pdf), str(self.saida), "--ocr", "--ate", "2"])
        conteudo = self.saida.read_text("utf-8")
        self.assertNotIn("OCR skipped", conteudo)
        self.assertEqual(sorted(dict(buscar_texto.paginas(conteudo)).keys()), [1, 2])


if __name__ == "__main__":
    unittest.main()
