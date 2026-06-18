"""
Estado da grade e inicializacao.

Estados:
0 = IGNORANTE
1 = ESPALHADOR
2 = INATIVO
"""

import random

IGNORANTE = 0
ESPALHADOR = 1
INATIVO = 2


def criar_grade(
    linhas: int,
    colunas: int,
    percentual_espalhadores: float = 0.02,
    semente: int = 42,
) -> list:
    """
    Cria grade inicial. Maioria ignorante, fracao espalhadora.

    Returns:
        list[list[int]]: matriz `linhas` x `colunas` com valores em {0,1,2}.
    """
    if linhas <= 0 or colunas <= 0:
        raise ValueError("linhas/colunas devem ser > 0")
    if not (0.0 <= percentual_espalhadores <= 1.0):
        raise ValueError("percentual_espalhadores deve estar em [0.0, 1.0]")

    rng = random.Random(semente)

    grade = [[IGNORANTE for _ in range(colunas)] for _ in range(linhas)]

    total_celulas = linhas * colunas
    total_espalhadores = int(total_celulas * percentual_espalhadores)

    colocados = 0
    while colocados < total_espalhadores:
        i = rng.randint(0, linhas - 1)
        j = rng.randint(0, colunas - 1)
        if grade[i][j] == IGNORANTE:
            grade[i][j] = ESPALHADOR
            colocados += 1

    return grade


def contar_estados(grade: list) -> dict:
    """
    Conta celulas em cada estado.

    Returns:
        {"ignorante": int, "espalhador": int, "inativo": int}
    """
    contagem = {"ignorante": 0, "espalhador": 0, "inativo": 0}
    mapa = {
        IGNORANTE: "ignorante",
        ESPALHADOR: "espalhador",
        INATIVO: "inativo",
    }
    for linha in grade:
        for celula in linha:
            contagem[mapa[celula]] += 1
    return contagem