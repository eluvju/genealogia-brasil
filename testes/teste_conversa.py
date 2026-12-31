"""conversa.py: lembranças no WhatsApp. A conversa é inventada."""
import contextlib
import datetime
import io
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

CASA = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CASA / "ferramentas"))
import conversa  # noqa: E402

CONVERSA = """12/03/2024 14:00 - As mensagens são protegidas com a criptografia de ponta a ponta.
12/03/2024 14:05 - Tia Iara: bom dia, já casou o sono com o café?
12/03/2024 14:06 - Tia Iara: A mãe da vó se chamava Rita Curió
veio do Ipê em 1902
12/03/2024 14:07 - Tia Iara: PTT-0001.opus (arquivo anexado)
12/03/2024 14:09 - Davi: que legal
13/03/2024 09:00 - Davi: chego às 2 da tarde
"""


class Conversa(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.pasta = Path(t.name)
        self.casa = self.pasta / "minha-familia"
        self.casa.mkdir()
        self.zip = self.pasta / "Conversa do WhatsApp com Tia Iara.zip"
        with zipfile.ZipFile(self.zip, "w") as z:
            z.writestr("Conversa do WhatsApp com Tia Iara.txt", CONVERSA)
            z.writestr("PTT-0001.opus", b"som")
            z.writestr("../../fora.opus", b"nao")

    def roda(self, *args):
        s = io.StringIO()
        with contextlib.redirect_stdout(s):
            conversa.main([str(self.zip), "--casa", str(self.casa), *args])
        return s.getvalue()

    def guarda(self, *args):
        """Vê a lista e guarda com o código que apareceu nela, como a pessoa faz."""
        return self.roda(*args, "--guardar", re.search(r"--guardar (\w{4})", self.roda(*args))[1])

    def troca(self, texto, **anexos):
        with zipfile.ZipFile(self.zip, "w") as z:
            z.writestr("Conversa do WhatsApp com Tia Iara.txt", texto)
            for nome, dados in anexos.items():
                z.writestr(nome, dados)

    def lista(self):
        nomes = conversa.nomes
        nomes.gravar([nomes.linha("Bento Jatobá", nasceu="1880", morreu="1950")], self.casa / "nomes.csv")

    def gravados(self):
        return sorted(p.relative_to(self.casa).as_posix() for p in self.casa.rglob("*") if p.is_file())

    def test_separa_a_lembranca_do_bom_dia(self):
        s = self.roda()
        self.assertIn("Rita Curió / veio do Ipê em 1902", s)
        self.assertIn("áudio: PTT-0001.opus", s)
        self.assertNotRegex(s, "bom dia|2 da tarde|que legal")
        self.assertIn("1 parece lembrança", s)

    def test_acha_pelo_nome_da_lista(self):
        familia = [{**dict.fromkeys(conversa.nomes.COLUNAS, ""), "nome": "Bento Jatobá", "nasceu": "1880", "morreu": "1950"}]
        msgs = conversa.mensagens("12/03/2024 14:05 - Iara: o Bento Jatobá gostava de rede")
        self.assertEqual(conversa.separa(msgs, familia), [(0, ["Bento Jatobá"])])

    def test_filtros(self):
        self.assertIn("0 parecem", self.roda("--de", "Davi"))
        self.assertIn("2 da tarde", self.roda("--sobre", "chego"))

    def test_iphone_e_celular_em_ingles(self):
        m = conversa.mensagens("\u200e[3/14/24, 2:05:33\u202fPM] Iara: oi\n[3/15/24, 2:06:00 PM] Iara: \u200e<attached: 0001-PHOTO.jpg>")
        self.assertEqual([x["dia"] for x in m], [datetime.date(2024, 3, 14), datetime.date(2024, 3, 15)])
        self.assertEqual(m[1]["anexo"], "0001-PHOTO.jpg")

    def test_guardar_so_escreve_na_pasta_da_familia(self):
        self.guarda()
        self.assertEqual(sorted(p.relative_to(self.pasta).as_posix() for p in self.pasta.rglob("*") if p.is_file()),
                         ["Conversa do WhatsApp com Tia Iara.zip", "minha-familia/audios/2024_conversa_tia-iara.txt", "minha-familia/entrada/PTT-0001.opus"])
        self.assertIn("memória da família", (self.casa / "audios/2024_conversa_tia-iara.txt").read_text("utf-8"))
        with self.assertRaises(SystemExit):
            self.guarda()

    def test_anexo_de_mesmo_nome_nao_apaga_o_que_ja_estava(self):
        (self.casa / "entrada").mkdir()
        (self.casa / "entrada/PTT-0001.opus").write_bytes(b"outro som")
        self.guarda()
        self.assertEqual((self.casa / "entrada/PTT-0001.opus").read_bytes(), b"outro som")
        self.assertEqual((self.casa / "entrada/PTT-0001_2.opus").read_bytes(), b"som")

    def test_nada_e_gravado_sem_ver_a_lista(self):
        for args in (["--guardar"], ["--guardar", "0000"], ["--sobre", "chego", "--guardar", re.search(r"--guardar (\w{4})", self.roda())[1]]):
            with self.subTest(args), self.assertRaisesRegex(SystemExit, "Nada foi gravado"):
                self.roda(*args)
        self.assertEqual(self.gravados(), [])

    def test_o_codigo_so_aparece_com_a_lista_inteira(self):
        self.troca("".join(f"12/03/2024 14:0{n} - Iara: a mãe da vó falava do caso {n}\n" for n in range(3)))
        s = self.roda("--max", "2")
        self.assertIn("Faltam 1 para ver", s)
        self.assertNotRegex(s, r"--guardar \w{4}")
        self.assertRegex(self.roda("--max", "3"), r"--guardar \w{4}")

    def test_tirar_deixa_de_fora_a_mensagem_e_a_foto(self):
        self.troca("12/03/2024 09:00 - Iara: a mãe da vó veio do Ipê\n12/03/2024 09:01 - Iara: IMG-0007.jpg (arquivo anexado)\n12/03/2024 09:02 - Iara: PTT-0002.opus (arquivo anexado)\n"
                   "12/03/2024 09:03 - Iara: IMG-0008.jpg (arquivo anexado)\nmeu irmão do tio Zeno no hospital\n", **{"IMG-0007.jpg": b"neto", "PTT-0002.opus": b"som", "IMG-0008.jpg": b"hospital"})
        with self.assertRaisesRegex(SystemExit, "não achei na lista: 9"):
            self.roda("--tirar", "9")
        self.guarda("--tirar", "2,IMG-0007.jpg")
        self.assertEqual(self.gravados(), ["audios/2024_conversa_tia-iara.txt", "entrada/PTT-0002.opus"])
        self.assertNotRegex((self.casa / "audios/2024_conversa_tia-iara.txt").read_text("utf-8"), "hospital|IMG-000")

    def test_quem_viu_sem_a_mensagem_nao_guarda_com_ela(self):
        self.troca("12/03/2024 09:00 - Iara: a mãe da vó veio do Ipê\n12/03/2024 11:00 - Iara: a irmã do tio está internada\n")
        s = self.roda("--tirar", "2")
        self.assertNotIn("internada", s)
        with self.assertRaisesRegex(SystemExit, "Nada foi gravado"):
            self.roda("--guardar", re.search(r"--guardar (\w{4})", s)[1])
        self.assertEqual(self.gravados(), [])

    def test_sobrenome_sozinho_nao_escolhe_mensagem(self):
        self.lista()
        self.troca("12/03/2024 09:00 - Iara: o Pedro Jatobá operou o joelho ontem\n12/03/2024 11:00 - Iara: o Tomé Jatobá veio do Ipê em 1902\n")
        s = self.roda()
        self.assertNotRegex(s, "joelho|Pedro")
        self.assertRegex(s, r"Tom. Jatob. \(fora da lista\); vida antiga; ano")

    def test_foto_mandada_horas_depois_nao_vem_junto(self):
        self.troca("12/03/2024 09:00 - Iara: a mãe da vó veio do Ipê\n12/03/2024 09:04 - Iara: PTT-0002.opus (arquivo anexado)\n12/03/2024 22:00 - Iara: IMG-0009.jpg (arquivo anexado)\n",
                   **{"PTT-0002.opus": b"som", "IMG-0009.jpg": b"neto"})
        self.assertNotIn("IMG-0009", self.roda())
        self.guarda()
        self.assertEqual(self.gravados(), ["audios/2024_conversa_tia-iara.txt", "entrada/PTT-0002.opus"])

    def test_hora_do_iphone_em_ingles(self):
        m = conversa.mensagens("[3/14/24, 12:05:33 AM] Iara: oi\n[3/14/24, 12:06:00 PM] Iara: oi\n[3/14/24, 2:06:00 PM] Iara: oi")
        self.assertEqual([x["minuto"] for x in m], [5, 12 * 60 + 6, 14 * 60 + 6])

    def test_certidao_com_espaco_no_nome(self):
        self.troca("12/03/2024 09:00 - Iara: Certidão da vó Rita.pdf (arquivo anexado)\n12/03/2024 11:00 - Iara: boleto de março.pdf (arquivo anexado)\n", **{"Certidão da vó Rita.pdf": b"papel", "boleto de março.pdf": b"conta"})
        s = self.roda()
        self.assertIn("documento: Certidão da vó Rita.pdf", s)
        self.assertNotIn("boleto", s)
        self.guarda()
        self.assertEqual((self.casa / "entrada/Certidão da vó Rita.pdf").read_bytes(), b"papel")

    def test_diz_o_anexo_que_nao_veio(self):
        self.troca("12/03/2024 09:00 - Iara: a mãe da vó veio do Ipê\n12/03/2024 09:01 - Iara: PTT-0002.opus (arquivo anexado)\n")
        self.assertIn("Não vieram com a conversa: PTT-0002.opus", self.guarda())

    def test_arquivo_que_nao_e_conversa(self):
        ruim = self.pasta / "outro.txt"
        ruim.write_text("lista de compras", "utf-8")
        self.zip = ruim
        with self.assertRaises(SystemExit):
            self.roda()


if __name__ == "__main__":
    unittest.main()
