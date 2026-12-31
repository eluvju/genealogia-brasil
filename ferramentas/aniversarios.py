#!/usr/bin/env python3
"""As datas da família: quem dos antepassados nasceu, casou ou morreu nos próximos dias, e quantos anos faz.

  python3 ferramentas/aniversarios.py                  os próximos 30 dias
  python3 ferramentas/aniversarios.py --dias 90
  python3 ferramentas/aniversarios.py --ano            o ano inteiro
  python3 ferramentas/aniversarios.py --agenda         grava minha-familia/datas-da-familia.ics, para o Google, o iPhone ou o Outlook

É um bom motivo para mandar mensagem no grupo da família, e a conversa puxa lembrança. Só entra data com dia e mês, e só de
quem já morreu. Lê minha-familia/arvore/dados/ e não acessa a internet. Só --agenda grava arquivo.
"""
import argparse
import datetime
import hashlib
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
sys.path.insert(0, str(AQUI / "arvore"))
import auditar  # noqa: E402
import faltam  # noqa: E402

CASA = AQUI.parent / "minha-familia"
MESES = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
INCERTA = re.compile(r"\b(?:antes|depois|entre|cerca|volta|talvez|ou)\b|\?", re.I)  # "antes de 12/05/1850" não é aniversário


def dia_certo(bloco):
    texto = str(bloco.get("texto") or "") if isinstance(bloco, dict) else str(bloco or "")
    return None if INCERTA.search(texto) else auditar.data_exata(texto)


def datas(a):
    """[(data, "nascimento", nome)] de quem já morreu. O casamento dos dois aparece uma vez."""
    r = []
    for pos in a.mortos():
        p = a.p[pos]
        for campo in ("nasc", "morte"):
            dia = dia_certo(p.get(campo))
            if dia:
                texto = str(p[campo].get("texto") or "") if isinstance(p[campo], dict) else str(p[campo])
                outro = "batismo" if campo == "nasc" and re.search(r"bati[sz]", texto, re.I) else "enterro" if campo == "morte" and re.search(r"sepult|enterr", texto, re.I) else ""
                r.append((dia, outro or {"nasc": "nascimento", "morte": "morte"}[campo], a.nome(pos)))
        par = pos ^ 1
        for f in faltam.fatos_da_ficha(p):
            texto, dia = str(f.get("texto") or ""), dia_certo(f.get("data"))
            if not dia or not faltam.CASOU.search(texto):
                continue
            # o outro só é dito quando está na árvore, já morreu e é ele que o texto cita: o segundo marido pode estar vivo
            junto = pos > 1 and par in a.p and a.dono(par) not in a.vivas and faltam.tem_nome(a.nomes(par), texto)
            r.append((dia, "casamento", " e ".join(a.nome(q) for q in sorted((pos, par))) if junto else a.nome(pos)))
    return sorted(set(r))


def neste_ano(dia, ano):
    """O aniversário de 29 de fevereiro cai em 28 quando o ano não é bissexto."""
    try:
        return dia.replace(year=ano)
    except ValueError:
        return datetime.date(ano, 2, 28)


def proxima(dia, hoje):
    neste = neste_ano(dia, hoje.year)
    return neste if neste >= hoje else neste_ano(dia, hoje.year + 1)


def proximas(lista, hoje, dias):
    """[(quando cai, quantos anos faz, o quê, quem, data)], do mais perto para o mais longe."""
    r = [(proxima(d, hoje), d, que, quem) for d, que, quem in lista]
    return sorted((q, q.year - d.year, que, quem, d) for q, d, que, quem in r if (q - hoje).days <= dias)


def frase(quando, anos, que, quem, dia, hoje):
    falta = (quando - hoje).days
    perto = "hoje" if not falta else "amanhã" if falta == 1 else f"em {falta} dias"
    redondo = "  <- data redonda" if anos and anos % 50 == 0 else ""
    return f"  {quando.day} de {MESES[quando.month - 1]} ({perto}): {anos} {'ano' if anos == 1 else 'anos'} {'da' if que == 'morte' else 'do'} {que} de {quem}, em {dia:%d/%m/}{dia.year}{redondo}"


# ---------- a agenda ----------

def dobra(linha):
    """O formato .ics pede linhas de até 75 bytes. A continuação começa com um espaço."""
    r, atual = [], ""
    for c in linha:
        if len((atual + c).encode("utf-8")) > 74:
            r.append(atual)
            atual = " "
        atual += c
    return "\r\n".join([*r, atual])


def agenda(lista, hoje):
    linhas = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//genealogia-brasil//aniversarios.py//PT", "CALSCALE:GREGORIAN"]
    for dia, que, quem in lista:
        comeca = proxima(dia, hoje)
        if (dia.month, dia.day) == (2, 29):
            comeca = datetime.date(comeca.year, 2, 28)  # em 29 de fevereiro, a agenda só lembraria de quatro em quatro anos
        codigo = hashlib.sha256(f"{dia}{que}{quem}".encode()).hexdigest()[:24]
        texto = re.sub(r"([\\;,])", r"\\\1", f"{que.capitalize()} de {quem} ({dia.year})".replace("\n", " "))
        linhas += ["BEGIN:VEVENT", f"UID:{codigo}@genealogia-brasil", f"DTSTAMP:{hoje:%Y%m%d}T000000Z", f"DTSTART;VALUE=DATE:{comeca:%Y%m%d}", "RRULE:FREQ=YEARLY", f"SUMMARY:{texto}", "TRANSP:TRANSPARENT", "END:VEVENT"]
    return "\r\n".join(map(dobra, [*linhas, "END:VCALENDAR"])) + "\r\n"


def main(argv=None, hoje=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dados", type=Path, default=CASA / "arvore" / "dados", help="pasta com pessoas.json")
    ap.add_argument("--dias", type=int, default=30, help="até quantos dias para a frente (30)")
    ap.add_argument("--ano", action="store_true", help="o ano inteiro")
    ap.add_argument("--agenda", nargs="?", type=Path, const=CASA / "datas-da-familia.ics", help="grava um arquivo .ics para a agenda do celular")
    o = ap.parse_args(argv)
    hoje = hoje or datetime.date.today()
    if not (o.dados / "pessoas.json").is_file():
        sys.exit(f"Não achei {o.dados / 'pessoas.json'}. Este script lê a árvore: veja ferramentas/arvore/README.md")
    a = faltam.Arvore(o.dados, hoje.year)
    lista = datas(a)
    if not lista:
        sys.exit("Nenhum antepassado tem data com dia e mês ainda. Ela vem do batismo, do registro, do casamento ou do óbito: python3 ferramentas/faltam.py diz qual falta.")
    if o.agenda:
        if o.agenda.suffix.lower() != ".ics":
            sys.exit("O arquivo da agenda termina em .ics.")
        o.agenda.parent.mkdir(parents=True, exist_ok=True)
        o.agenda.write_bytes(agenda(lista, hoje).encode("utf-8"))
        print(f"{len(lista)} datas em {o.agenda}. Abra no celular ou importe na agenda: elas voltam todo ano. O arquivo tem nomes da família: mande só para quem é dela.")
        return
    dias = 366 if o.ano else max(o.dias, 0)
    perto = proximas(lista, hoje, dias)
    print(f"{a.titulo}: {'o ano inteiro' if o.ano else f'os próximos {dias} dias'}\n")
    if perto:
        print("\n".join(frase(*x, hoje) for x in perto))
    else:
        print("Nada nesses dias. A próxima data:\n" + frase(*proximas(lista, hoje, 366)[0], hoje))
    print("\nPara ter tudo na agenda do celular: --agenda")


if __name__ == "__main__":
    from saida import acentos
    acentos()
    main()
