"""
Versao sequencial (baseline).

Wrapper sobre `base/`. Importa logica pura, adiciona:
- validacao de params
- medicao de tempo por geracao
- formatacao do retorno no contrato de `interface.py`
"""

import time

from base import criar_grade, contar_estados, proxima_geracao
from interface import validar_parametros


def executar(
    linhas: int,
    colunas: int,
    geracoes: int,
    percentual_espalhadores: float,
    limiar_convencimento: int,
    semente: int,
    **kwargs,
) -> dict:
    """Sequencial: 1 geracao por vez, 1 thread."""
    validar_parametros(linhas, colunas, geracoes, percentual_espalhadores, limiar_convencimento)

    grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)

    tempos_por_geracao = []
    contagens = []

    for _ in range(geracoes):
        inicio = time.perf_counter()
        grade = proxima_geracao(grade, limiar_convencimento)
        fim = time.perf_counter()

        tempos_por_geracao.append(fim - inicio)
        contagens.append(contar_estados(grade))

        if contagens[-1]["espalhador"] == 0:
            break

    return {
        "tempos_por_geracao": tempos_por_geracao,
        "contagens": contagens,
        "tempo_total": sum(tempos_por_geracao),
        "geracoes_rodadas": len(tempos_por_geracao),
        "metadata": {"versao": "sequencial"},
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
    )
    print(f"Tempo total: {res['tempo_total']:.4f}s")
    print(f"Geracoes: {res['geracoes_rodadas']}")
    print(f"Final: {res['contagens'][-1]}")