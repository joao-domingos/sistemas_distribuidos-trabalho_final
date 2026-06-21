"""Permite executar a versao paralela com: python -m paralelo."""

import config

from . import executar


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
