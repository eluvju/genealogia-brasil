from .familia import incluir


def iniciar_pesquisa(nome: str) -> dict:
    """Com autorização, inicie uma pesquisa por um antepassado falecido. No piloto use nomes fictícios."""
    return dict(pessoa=incluir(nome), pergunta=None)
