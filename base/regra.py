"""
Regra de propagacao. Vizinhaca de Moore (8 vizinhos).

Funcoes puras: mesma entrada -> mesma saida. Sem side effects.
"""

from copy import deepcopy

from .grade import IGNORANTE, ESPALHADOR, INATIVO


def contar_vizinhos_espalhadores(grade: list, i: int, j: int) -> int:
    """
    Conta vizinhos (Moore) que sao ESPALHADOR.

    Vizinhaca Moore = 8 celulas ao redor (incluindo diagonais).
        A B C
        D   E
        F G H
    Celula central excluida. Bordas: vizinhos fora da grade ignorados.
    """
    linhas = len(grade)
    colunas = len(grade[0])
    total = 0
    for di in (-1, 0, 1):
        for dj in (-1, 0, 1):
            if di == 0 and dj == 0:
                continue
            ni = i + di
            nj = j + dj
            if 0 <= ni < linhas and 0 <= nj < colunas:
                if grade[ni][nj] == ESPALHADOR:
                    total += 1
    return total


def proxima_geracao(grade: list, limiar_convencimento: int = 2) -> list:
    """
    Calcula proxima geracao.

    Regras:
    - IGNORANTE -> ESPALHADOR se >= `limiar_convencimento` vizinhos ESPALHADOR
    - ESPALHADOR -> INATIVO
    - INATIVO -> INATIVO

    Retorna NOVA grade (deepcopy). Original nao modificado.
    """
    if limiar_convencimento < 1:
        raise ValueError("limiar_convencimento deve ser >= 1")

    linhas = len(grade)
    colunas = len(grade[0])
    nova_grade = deepcopy(grade)

    for i in range(linhas):
        for j in range(colunas):
            estado = grade[i][j]
            if estado == IGNORANTE:
                if contar_vizinhos_espalhadores(grade, i, j) >= limiar_convencimento:
                    nova_grade[i][j] = ESPALHADOR
            elif estado == ESPALHADOR:
                nova_grade[i][j] = INATIVO
            # INATIVO permanece INATIVO (copia ja feita)

    return nova_grade