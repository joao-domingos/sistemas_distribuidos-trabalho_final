"""
Versao paralela com Threads.

Divide a matriz em faixas horizontais (row-strip). Em cada geracao, todas as
threads leem a grade antiga e escrevem apenas nas linhas da sua faixa dentro da
nova grade. A troca de geracao acontece somente depois do join de todas as
threads, evitando atualizacao "ao vivo" e condicoes de corrida.
"""

import threading
import time

from base import ESPALHADOR, IGNORANTE, INATIVO, contar_estados, criar_grade
from interface import validar_parametros


def _validar_num_threads(num_threads: int) -> int:
    if not isinstance(num_threads, int):
        raise ValueError("num_threads deve ser inteiro")
    if num_threads <= 0:
        raise ValueError("num_threads deve ser > 0")
    return num_threads


def _dividir_linhas(total_linhas: int, num_threads: int) -> list:
    """Retorna faixas [inicio, fim) balanceadas entre as threads."""
    num_faixas = min(total_linhas, num_threads)
    base = total_linhas // num_faixas
    resto = total_linhas % num_faixas

    faixas = []
    inicio = 0
    for idx in range(num_faixas):
        tamanho = base + (1 if idx < resto else 0)
        fim = inicio + tamanho
        faixas.append((inicio, fim))
        inicio = fim
    return faixas


def _contar_vizinhos_espalhadores(grade: list, i: int, j: int) -> int:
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


def _processar_faixa(
    grade_atual: list,
    nova_grade: list,
    inicio: int,
    fim: int,
    limiar_convencimento: int,
) -> None:
    """Calcula as linhas [inicio, fim) da proxima geracao."""
    colunas = len(grade_atual[0])

    for i in range(inicio, fim):
        nova_linha = []
        for j in range(colunas):
            estado = grade_atual[i][j]

            if estado == IGNORANTE:
                vizinhos = _contar_vizinhos_espalhadores(grade_atual, i, j)
                if vizinhos >= limiar_convencimento:
                    nova_linha.append(ESPALHADOR)
                else:
                    nova_linha.append(IGNORANTE)
            elif estado == ESPALHADOR:
                nova_linha.append(INATIVO)
            else:
                nova_linha.append(INATIVO)

        nova_grade[i] = nova_linha


def proxima_geracao_paralela(
    grade: list,
    limiar_convencimento: int,
    num_threads: int,
) -> list:
    """
    Calcula uma geracao usando Threads e divisao explicita por linhas.

    A grade de entrada nao e modificada. Cada thread escreve em linhas distintas
    de `nova_grade`, entao nao ha escrita concorrente na mesma posicao.
    """
    faixas = _dividir_linhas(len(grade), num_threads)
    nova_grade = [None] * len(grade)
    threads = []

    for inicio, fim in faixas:
        thread = threading.Thread(
            target=_processar_faixa,
            args=(grade, nova_grade, inicio, fim, limiar_convencimento),
        )
        threads.append(thread)
        thread.start()

    for thread in threads:
        thread.join()

    return nova_grade


def executar(
    linhas: int,
    colunas: int,
    geracoes: int,
    percentual_espalhadores: float,
    limiar_convencimento: int,
    semente: int,
    **kwargs,
) -> dict:
    """Paralelo: uma geracao por vez, matriz dividida entre N threads."""
    validar_parametros(linhas, colunas, geracoes, percentual_espalhadores, limiar_convencimento)

    num_threads = _validar_num_threads(kwargs.get("num_threads", 4))
    num_threads_efetivas = min(linhas, num_threads)
    grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)

    tempos_por_geracao = []
    contagens = []

    for _ in range(geracoes):
        inicio = time.perf_counter()
        grade = proxima_geracao_paralela(grade, limiar_convencimento, num_threads_efetivas)
        fim = time.perf_counter()

        tempos_por_geracao.append(fim - inicio)
        contagem = contar_estados(grade)
        contagens.append(contagem)

        if contagem["espalhador"] == 0:
            break

    return {
        "tempos_por_geracao": tempos_por_geracao,
        "contagens": contagens,
        "tempo_total": sum(tempos_por_geracao),
        "geracoes_rodadas": len(tempos_por_geracao),
        "metadata": {
            "versao": "paralelo",
            "modelo": "threads-row-strip",
            "num_threads": num_threads,
            "num_threads_efetivas": num_threads_efetivas,
        },
    }


if __name__ == "__main__":
    import config

    res = executar(
        linhas=config.LINHAS,
        colunas=config.COLUNAS,
        geracoes=config.GERACOES,
        percentual_espalhadores=config.PERCENTUAL_ESPALHADORES,
        limiar_convencimento=config.LIMIAR_CONVENCIMENTO,
        semente=config.SEMENTE,
        num_threads=config.NUM_THREADS,
    )
    print(f"Tempo total: {res['tempo_total']:.4f}s")
    print(f"Geracoes: {res['geracoes_rodadas']}")
    print(f"Threads: {res['metadata']['num_threads_efetivas']}")
    print(f"Final: {res['contagens'][-1]}")
