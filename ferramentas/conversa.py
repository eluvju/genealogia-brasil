#!/usr/bin/env python3
"""Acha as lembranças da família dentro da conversa do WhatsApp: quem falou, de quem, e em que dia.

  python3 ferramentas/conversa.py "Conversa do WhatsApp com Tia Rita.zip"      mostra as lembranças, numeradas. Não grava nada
  python3 ferramentas/conversa.py conversa.txt --de "Tia Rita"                 só o que ela disse
  python3 ferramentas/conversa.py conversa.zip --sobre "Bento"                 só as mensagens que falam dele
  python3 ferramentas/conversa.py conversa.zip --guardar 4f2a --tirar 3,8      grava a lista já vista, menos a 3 e a 8

Como tirar a conversa: no WhatsApp, abra a conversa ou o grupo e escolha Exportar conversa. No Android fica nos três pontinhos, em Mais. No
iPhone, toque no nome lá em cima e desça até o fim. Mande para você mesmo e baixe no computador.

A tia já contou muita coisa em anos de mensagem, no meio dos bom-dias. O script separa as que falam de quem está na lista de nomes ou de
parentesco ("a mãe da vó"), e as que juntam duas pistas: vida antiga (nasceu, casou, veio de navio, sítio, apelido), ano, ou o
sobrenome da família. Mostra também os áudios e as fotos que a pessoa mandou nos dez minutos seguintes, porque a história
costuma estar neles.

Conversa tem assunto de gente viva. Por isso, nada é gravado sem ser visto: a lista termina com um código, e --guardar só aceita o
código da lista que apareceu inteira. O que não é da pesquisa sai com --tirar, pelo número da mensagem ou pelo nome da foto.

O script não acessa a internet e só escreve em minha-familia/. Mas, quando é o Claude que roda, as mensagens mostradas entram na
conversa com ele: diga isso à pessoa antes, e use --de ou --sobre para mostrar menos. É lembrança, e não prova: entra como
"memória da família". Peça licença a quem contou.
"""
import argparse
import datetime
import hashlib
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import nomes  # noqa: E402

CASA = AQUI.parent / "minha-familia"
MARCAS = dict.fromkeys(map(ord, "\u200e\u200f\u202a\u202b\u202c\u2068\u2069\ufeff"))  # letras invisíveis que o iPhone põe no meio
# Android: "12/03/2024 14:05 - Tia Rita: oi". iPhone: "[12/03/2024, 14:05:33] Tia Rita: oi". O ano pode ter dois números
LINHA = re.compile(r"^\[?(\d{1,2})[/.](\d{1,2})[/.](\d{2,4}),?\s+(?:às\s+)?(\d{1,2}:\d{2})(?::\d{2})?(?:\s*([ap])\.?\s?m\.?)?\]?\s*(?:[-–]\s*)?(.*)$", re.I)
# o nome pode ter espaço: "Certidão da vó Rita.pdf (arquivo anexado)"
ANEXO = re.compile(r"<(?:anexado|attached):\s*([^>]+)>|^\s*([^\s/\\:][^\n/\\:]*?\.\w{2,5})\s*\((?:arquivo anexado|file attached)\)", re.I)
SEM_ARQUIVO = re.compile(r"<(?:m[íi]dia oculta|arquivo de m[íi]dia oculto|media omitted)>|(?:[áa]udio|imagem|image|audio|v[íi]deo) (?:ocultad[oa]|omitted)", re.I)
TIPO = {".opus": "áudio", ".ogg": "áudio", ".m4a": "áudio", ".mp3": "áudio", ".aac": "áudio", ".jpg": "foto", ".jpeg": "foto", ".png": "foto", ".webp": "figurinha", ".mp4": "vídeo", ".mov": "vídeo", ".pdf": "documento"}
GENTE = r"(?:av[oô]s?|av[óo]s?|v[oó]|v[oô]|vov[oóôò]|voinh[oa]|nonn[oa]|non[oa]|pai|m[ãa]e|ti[oa]s?|bis[ao]?|bisav[óôo]s?|bisa|biso|trisav[óôo]s?|padrinh[oa]|madrinha|sogr[oa]|irm[ãa]o?s?|prim[oa]s?)"
PARENTE = re.compile(rf"\b(?:bisav[óôo]s?|bisa|biso|trisav[óôo]s?|tatarav[óôo]s?|(?:pais?|m[ãa]e|irm[ãa]o?s?|ti[oa]s?|prim[oa]s?)\s+d[aoe](?:\s+(?:meu|minha|seu|sua|noss[oa]))?\s+{GENTE})\b", re.I)
VIDA = re.compile(r"\b(?:nasceu|nascid[oa]|faleceu|morreu|batizad[oa]|batismo|casou|casaram|enterrad[oa]|sepultad[oa]|cemit[ée]rio|vi[úu]v[oa]|imigrante|navio|veio d[aoe]|vieram d[aoe]|chegou d[aoe]|descendente|sobrenome|apelido|chamavam|se chamava|registrad[oa]|cert[ií]d[ãa]o|cart[óo]rio|invent[áa]rio|heran[çc]a|s[íi]tio d[aoe]|fazenda d[aoe]|roça|escravizad[oa]|parteira|criad[oa] por|filh[oa] de|neto de|neta de|primeir[oa] (?:mulher|marido|esposa)|antigamente|naquele tempo)\b", re.I)
ANO = re.compile(r"(?<![\d/.,-])(1[789]\d\d)(?![\d/,-]|\.\d)")
LOGO_DEPOIS = 10  # minutos: o áudio que continua a história vem em seguida. À noite já é outro assunto


def mesmo_nome(arquivo):
    """O mac e o celular guardam o acento de dois jeitos: aqui viram um só."""
    return unicodedata.normalize("NFC", arquivo)


def ler_conversa(caminho):
    """(texto, {nome do anexo: como ler}). Do .zip, só o .txt da conversa é lido; os anexos ficam lá."""
    if caminho.suffix.lower() != ".zip":
        pasta = caminho.parent
        return decodifica(caminho.read_bytes()), {mesmo_nome(p.name): p.read_bytes for p in pasta.iterdir() if p.is_file() and p != caminho}
    try:
        z = zipfile.ZipFile(caminho)
    except zipfile.BadZipFile:
        sys.exit(f"Não consegui abrir {caminho}. Baixe de novo ou descompacte e passe o .txt.")
    dentro = [i for i in z.infolist() if not i.is_dir()]
    textos = [i for i in dentro if i.filename.lower().endswith(".txt")]
    alvo = max(textos, key=lambda i: (bool(re.search(r"whatsapp|_chat|conversa", i.filename, re.I)), i.file_size), default=None)
    if not alvo:
        sys.exit("Este .zip não tem o texto da conversa. No WhatsApp, use Exportar conversa.")
    if alvo.file_size > 200_000_000:
        sys.exit("O texto da conversa é grande demais para ler.")
    # só o nome do arquivo conta: o caminho escrito dentro do .zip não decide onde nada é gravado
    return decodifica(z.read(alvo)), {mesmo_nome(re.split(r"[/\\]", i.filename)[-1]): (lambda i=i: z.read(i)) for i in dentro if i is not alvo}


def decodifica(bruto):
    try:
        return bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        return bruto.decode("cp1252", errors="replace")


def mensagens(texto):
    """[{dia, hora, minuto, de, texto, anexo}]. A linha sem data continua a mensagem de cima; aviso do WhatsApp não tem autor e sai."""
    lidas = []
    for linha in texto.translate(MARCAS).replace("\u202f", " ").replace("\xa0", " ").splitlines():
        m = LINHA.match(linha)
        if m:
            lidas.append((m, [m[6]]))
        elif lidas:
            lidas[-1][1].append(linha)
    # celular em inglês escreve o mês antes: se algum "mês" passa de 12, é isso
    mes_antes = any(int(m[2]) > 12 for m, _ in lidas) and not any(int(m[1]) > 12 for m, _ in lidas)
    r = []
    for m, partes in lidas:
        d, mes = (int(m[2]), int(m[1])) if mes_antes else (int(m[1]), int(m[2]))
        ano = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
        try:
            dia = datetime.date(ano, mes, d)
        except ValueError:
            continue
        de, dois, corpo = "\n".join(partes).partition(": ")
        if not dois or "\n" in de or len(de) > 60:
            continue
        a = ANEXO.search(corpo)
        anexo = mesmo_nome((a[1] or a[2]).strip()) if a else "não veio" if SEM_ARQUIVO.search(corpo) else ""
        corpo = SEM_ARQUIVO.sub("", ANEXO.sub("", corpo)).strip()
        h, minuto = map(int, m[4].split(":"))
        h = h % 12 + 12 * (m[5].lower() == "p") if m[5] else h
        r.append({"dia": dia, "hora": m[4] + (f" {m[5].lower()}m" if m[5] else ""), "minuto": h * 60 + minuto, "de": de.strip(), "texto": corpo, "anexo": anexo})
    return r


def separa(msgs, familia, de=None, sobre=None):
    """Põe em cada mensagem os motivos de ela interessar: quem é citado, parentesco, vida antiga, ano."""
    pessoas = [nomes.Pessoa(x) for x in familia if x["tipo"] != "não é"]
    achados, soltos = nomes.procurar([(n, m["texto"]) for n, m in enumerate(msgs) if m["texto"]], pessoas) if pessoas else ({}, {})
    citados, de_fora = {}, {}
    for p in pessoas:
        for a in achados[id(p)]:
            if a["forca"] > 1:
                citados.setdefault(a["pagina"], []).append(p.nome)
    # quem tem o sobrenome e não está na lista quase sempre está vivo: sozinho, "o Pedro Jatobá operou o joelho" não interessa
    for sobrenome, casos in soltos.items():
        for lista in casos.values():
            for n, escrito, _ in lista:
                de_fora.setdefault(n, []).append(f"{escrito} (fora da lista)")
    escolhidas = []
    quer = nomes.limpo(sobre) if sobre else ""
    for n, m in enumerate(msgs):
        if de and nomes.limpo(de) not in nomes.limpo(m["de"]):
            continue
        texto, motivos = m["texto"], []
        for nomes_ditos in (citados.get(n), de_fora.get(n)):
            if nomes_ditos:
                motivos.append(", ".join(dict.fromkeys(nomes_ditos)))
        if PARENTE.search(texto):
            motivos.append("parentesco")
        if VIDA.search(texto):
            motivos.append("vida antiga")
        if ANO.search(texto):
            motivos.append("ano")
        no_arquivo = re.sub(r"[_-]+", " ", Path(m["anexo"]).stem) if m["anexo"] != "não veio" else ""
        papel = bool(VIDA.search(no_arquivo) or PARENTE.search(no_arquivo))
        if papel:  # "Certidão da vó Rita.pdf" vem sem mensagem nenhuma
            motivos.append("nome do arquivo")
        if quer:
            if not re.search(rf"\b{re.escape(quer)}", nomes.limpo(f"{texto} {no_arquivo}")):
                continue
            motivos = motivos or ["fala de quem você pediu"]
        # "casou" ou "2 da tarde" sozinhos são conversa de hoje: vale nome da lista, parentesco, ou duas pistas juntas
        elif not (n in citados or papel or "parentesco" in motivos or len(motivos) > 1):
            continue
        escolhidas.append((n, motivos))
    return escolhidas


def anexos_perto(msgs, n, sem=()):
    """O que veio junto ou logo depois, da mesma pessoa: até seis mensagens adiante, e no máximo dez minutos. sem: os que a pessoa tirou."""
    r = [msgs[n]["anexo"]] if msgs[n]["anexo"] else []
    for m in msgs[n + 1:n + 7]:
        if m["dia"] != msgs[n]["dia"] or m["de"] != msgs[n]["de"] or m["minuto"] - msgs[n]["minuto"] > LOGO_DEPOIS:
            break
        if m["anexo"]:
            r.append(m["anexo"])
    return [a for a in r if a not in sem]


def tipo_do(anexo):
    return TIPO.get(Path(anexo).suffix.lower(), "arquivo")


def escreve(msgs, escolhidas, sem=(), numeros=None):
    linhas, dia = [], None
    for n, motivos in escolhidas:
        m = msgs[n]
        if m["dia"] != dia:
            dia = m["dia"]
            linhas += ["", f"{dia:%d/%m/%Y}"]
        linhas.append(f"  {f'{numeros[n]}. ' if numeros else ''}{m['de']}, {m['hora']}: {re.sub(chr(10) + '+', ' / ', m['texto'])}".rstrip())
        linhas.append(f"      ({'; '.join(motivos)})")
        for a in anexos_perto(msgs, n, sem):
            linhas.append("      logo depois veio um áudio, foto ou vídeo que não está no arquivo: exporte com mídia" if a == "não veio" else f"      {tipo_do(a)}: {a}")
    return linhas


def codigo(msgs, escolhidas, sem=()):
    """Muda se a lista muda: assim só dá para guardar a lista que foi vista."""
    return hashlib.sha256("\n".join(escreve(msgs, escolhidas, sem)).encode("utf-8")).hexdigest()[:4]


def guarda(casa, origem, msgs, escolhidas, anexos, sem=()):
    """O texto vai para audios/, onde ficam as conversas. O que veio anexado vai para entrada/, para ser lido e receber nome."""
    base = re.sub(r"[^a-z0-9]+", "-", nomes.limpo(re.sub(r"^(?:Conversa do WhatsApp com|WhatsApp Chat (?:with|-))\s*", "", origem.stem, flags=re.I))).strip("-") or "conversa"
    destino = casa / "audios" / f"{msgs[escolhidas[-1][0]]['dia'].year}_conversa_{base}.txt"
    if destino.exists():
        sys.exit(f"Já existe {destino}. Não mexi em nada: mude o nome dele ou apague, e rode de novo.")
    copiados, faltam, entrada = [], [], casa / "entrada"
    for n, _ in escolhidas:
        for a in anexos_perto(msgs, n, sem):
            nome = re.split(r"[/\\]", a)[-1]
            if nome not in anexos and nome not in faltam and a != "não veio":
                faltam.append(nome)
            if nome in anexos and nome not in copiados and Path(nome).suffix.lower() in TIPO and TIPO[Path(nome).suffix.lower()] != "figurinha":
                entrada.mkdir(parents=True, exist_ok=True)
                dados, novo, k = anexos[nome](), entrada / nome, 2
                while novo.exists() and novo.read_bytes() != dados:  # outra foto com o mesmo nome: as duas ficam
                    novo, k = entrada / f"{Path(nome).stem}_{k}{Path(nome).suffix}", k + 1
                if not novo.exists():
                    novo.write_bytes(dados)
                copiados.append(nome)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(f"Lembranças tiradas da conversa {origem.name}, em {datetime.date.today():%d/%m/%Y}. É memória da família, e não prova.\n" + "\n".join(escreve(msgs, escolhidas, sem)) + "\n", "utf-8")
    print(f"Guardei {len(escolhidas)} {'mensagem' if len(escolhidas) == 1 else 'mensagens'} em {destino}")
    if copiados:
        print(f"{len(copiados)} {'anexo' if len(copiados) == 1 else 'anexos'} em {entrada}: {', '.join(copiados)}. Ouça e escreva o que dizem, um .txt com o mesmo nome ao lado.")
    if faltam:
        print(f"Não vieram com a conversa: {', '.join(faltam)}. Exporte de novo com mídia, ou peça a quem mandou.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("arquivo", type=Path, help="o .zip ou o .txt que o WhatsApp exportou")
    ap.add_argument("--de", help="só as mensagens de uma pessoa")
    ap.add_argument("--sobre", help="só as mensagens que têm esta palavra")
    ap.add_argument("--guardar", metavar="CÓDIGO", nargs="?", const="", help="grava a lista já vista em minha-familia/audios, e os anexos dela em minha-familia/entrada. O código aparece no fim da lista")
    ap.add_argument("--tirar", metavar="LISTA", default="", help="o que não é para mostrar nem guardar, com vírgula: números da lista e nomes de anexo, como 3,8,IMG-0007.jpg")
    ap.add_argument("--max", type=int, default=40, help="quantas mensagens mostrar (o normal é 40)")
    ap.add_argument("--casa", type=Path, default=CASA, help="a pasta da família (padrão: minha-familia)")
    o = ap.parse_args(argv)
    if not o.arquivo.is_file():
        sys.exit(f"Não achei {o.arquivo}")
    texto, anexos = ler_conversa(o.arquivo)
    msgs = mensagens(texto)
    if not msgs:
        sys.exit("Não reconheci as mensagens. O arquivo precisa ser o que sai de Exportar conversa, no WhatsApp.")
    familia = nomes.ler(o.casa / "nomes.csv")
    escolhidas = separa(msgs, familia, o.de, o.sobre)
    print(f"{len(msgs)} mensagens, de {msgs[0]['dia']:%d/%m/%Y} a {msgs[-1]['dia']:%d/%m/%Y}. {len(escolhidas)} {'parece' if len(escolhidas) == 1 else 'parecem'} lembrança da família.")
    if not familia:
        print("Ainda não há lista de nomes: procurei só pelas palavras de parentesco e de vida antiga. Com a lista, acho também pelos nomes.")
    if not escolhidas:
        return
    numeros = {n: k for k, (n, _) in enumerate(escolhidas, 1)}
    pedidos = {mesmo_nome(x.strip()) for x in o.tirar.split(",") if x.strip()}
    ficam = [x for x in escolhidas if str(numeros[x[0]]) not in pedidos]
    # mensagem tirada leva junto o anexo dela, mesmo que outra lembrança tenha vindo logo antes
    sem = pedidos | {msgs[n]["anexo"] for n, _ in escolhidas if str(numeros[n]) in pedidos} - {"não veio"}
    errados = pedidos - {str(k) for k in numeros.values()} - {a for n, _ in escolhidas for a in anexos_perto(msgs, n)}
    if errados:  # um número errado deixaria passar justo o que era para sair
        sys.exit(f"--tirar: não achei na lista: {', '.join(sorted(errados))}. Nada foi gravado.")
    if o.guardar is not None:
        # vale o código da lista inteira, com ou sem --tirar, ou o da lista que já apareceu sem o que foi tirado
        if o.guardar.strip().lower() not in (codigo(msgs, escolhidas), codigo(msgs, ficam, sem)):
            sys.exit(("Este código não é desta lista: ela mudou, ou o filtro é outro. " if o.guardar else "") + "Nada foi gravado. Rode de novo sem --guardar, leia a lista com a pessoa e use o código que aparece no fim.")
        if not ficam:
            sys.exit("Você tirou todas. Nada foi gravado.")
        guarda(o.casa, o.arquivo, msgs, ficam, anexos, sem)
        return
    print("\n".join(escreve(msgs, ficam[:o.max], sem, numeros)))
    print("\nÉ lembrança, e não prova. Pergunte mais a quem contou, e procure o papel.")
    if len(ficam) > o.max:
        print(f"Nada foi gravado. Faltam {len(ficam) - o.max} para ver: use --max {len(ficam)}, --de ou --sobre. O código para guardar só aparece com a lista inteira.")
    else:
        de_novo = f'--guardar {codigo(msgs, ficam, sem)}' + (f' --tirar "{o.tirar}"' if pedidos else "")
        print(f"Nada foi gravado. Leu tudo, e a pessoa quer guardar? Rode de novo com {de_novo}. Assunto e foto de gente viva ficam de fora com --tirar, como --tirar 3,8,IMG-0007.jpg.")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
