from .familia import continuar_pesquisa


def gerar_arvore() -> dict:
    """Monte a árvore em texto com origem de cada vínculo e hipóteses separadas."""
    pessoas = continuar_pesquisa()["pessoas"]
    nomes = {p["id"]: p["nome"] for p in pessoas}
    linhas, pendentes, incertos = [], [], set()
    for p in pessoas:
        if p["filho"] is None:
            linhas.append(p["nome"])
            continue
        linha = f'{nomes[p["filho"]]} ← {p["vinculo"]}: {p["nome"]} [{p["origem"]}]'
        if p["origem"] == "hipótese" or p["filho"] in incertos:
            incertos.add(p["id"])
            pendentes.append(linha)
        else:
            linhas.append(linha)
    return dict(arvore="\n".join(linhas), hipoteses=pendentes, aviso="Vínculos sem verificação independente.")
