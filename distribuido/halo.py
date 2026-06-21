"""Split grade em slabs + extrair halo + merge."""

from typing import List, Tuple


def dividir_grade(linhas: int, num_workers: int) -> List[Tuple[int, int]]:
    """Divide [0, linhas) em num_workers faixas contiguas. Returns [(i_start, i_end), ...] inclusivo-inclusivo."""
    if num_workers < 1:
        raise ValueError("num_workers >= 1")
    if num_workers > linhas:
        raise ValueError("num_workers > linhas (slab ficaria vazia)")

    faixas = []
    base = linhas // num_workers
    resto = linhas % num_workers

    inicio = 0
    for w in range(num_workers):
        tamanho = base + (1 if w < resto else 0)
        fim = inicio + tamanho - 1
        faixas.append((inicio, fim))
        inicio = fim + 1

    return faixas


def extrair_halo(grade: list, i_start: int, i_end: int, linhas_total: int) -> dict:
    """Extrai halo (linhas extras acima/abaixo) para a slab [i_start, i_end]."""
    halo_top = grade[i_start - 1] if i_start > 0 else None
    halo_bot = grade[i_end + 1] if i_end < linhas_total - 1 else None
    return {"top": halo_top, "bot": halo_bot}


def juntar_slabs(slabs: List[Tuple[int, int, list]], linhas_total: int) -> list:
    """Monta grade completa a partir de slabs. slabs: [(i_start, i_end, linhas), ...]"""
    grade = [[] for _ in range(linhas_total)]
    for i_start, i_end, linhas_slab in slabs:
        for offset, linha in enumerate(linhas_slab):
            grade[i_start + offset] = linha
    return grade