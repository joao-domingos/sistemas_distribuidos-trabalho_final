"""
Contrato entre versoes.

Sequencial, paralelo, distribuido implementam `executar` com mesma assinatura
e mesmo formato de retorno. Benchmark itera sobre as 3 sem saber detalhes internos.
"""

from typing import List, Dict, Any


Contagem = Dict[str, int]  # {"ignorante": int, "espalhador": int, "inativo": int}
Resultado = Dict[str, Any]


def executar(
    linhas: int,
    colunas: int,
    geracoes: int,
    percentual_espalhadores: float,
    limiar_convencimento: int,
    semente: int,
    **kwargs,
) -> Resultado:
    """
    Roda uma simulacao completa.

    Args:
        linhas: qtd linhas da grade
        colunas: qtd colunas da grade
        geracoes: max geracoes a simular
        percentual_espalhadores: fracao inicial de espalhadores (0.0 a 1.0)
        limiar_convencimento: min vizinhos espalhadores para convencer ignorante
        semente: seed do RNG, garante reprodutibilidade
        **kwargs: params especificos por versao:
            - paralelo: num_threads (int)
            - distribuido: num_workers (int), host (str), porta (int)

    Returns:
        {
            "tempos_por_geracao": [float, ...],   # 1 entrada por geracao rodada
            "contagens": [Contagem, ...],          # 1 entrada por geracao rodada
            "tempo_total": float,                   # soma de tempos_por_geracao
            "geracoes_rodadas": int,                # pode ser < geracoes se acabou
            "metadata": dict,                       # livre (num_threads, num_workers, etc)
        }

    Raises:
        ValueError: params invalidos (negativos, percentual > 1, etc)
    """
    raise NotImplementedError("versao deve implementar")


def validar_parametros(
    linhas: int,
    colunas: int,
    geracoes: int,
    percentual_espalhadores: float,
    limiar_convencimento: int,
) -> None:
    """Valida parametros comuns. Cada versao chama no inicio."""
    if linhas <= 0 or colunas <= 0:
        raise ValueError("linhas/colunas devem ser > 0")
    if geracoes <= 0:
        raise ValueError("geracoes deve ser > 0")
    if not (0.0 <= percentual_espalhadores <= 1.0):
        raise ValueError("percentual_espalhadores deve estar em [0.0, 1.0]")
    if limiar_convencimento < 1:
        raise ValueError("limiar_convencimento deve ser >= 1")