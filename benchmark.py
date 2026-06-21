"""
Benchmark framework.

Itera sobre versoes, roda cenarios, salva CSV. Cada versao implementa
`executar()` em `interface.py`. Benchmark nao sabe detalhes internos.

Uso:
    python benchmark.py                    # roda sequencial
    python benchmark.py --versoes seq par  # roda subset
    python benchmark.py --tudo             # roda todas (incluindo dist quando existir)
"""

import argparse
import csv
import itertools
import os
import time

import config
import sequencial
from interface import validar_parametros


VERSOES_DISPONIVEIS = {
    "sequencial": sequencial.executar,
}


def _importar_se_existir(nome_modulo: str, nome_fn: str = "executar"):
    """Tenta importar modulo. Retorna fn ou None."""
    try:
        mod = __import__(nome_modulo, fromlist=["*"])
        return getattr(mod, nome_fn, None)
    except ImportError:
        return None


def registrar_versoes():
    """Detecta paralelo/distribuido se existirem no projeto."""
    par = _importar_se_existir("paralelo")
    if par:
        VERSOES_DISPONIVEIS["paralelo"] = par

    dist = _importar_se_existir("distribuido.servidor")
    if dist:
        VERSOES_DISPONIVEIS["distribuido"] = dist


def gerar_cenarios(versao: str):
    """Gera lista de (nome_cenario, params) para uma versao."""
    cenarios = []

    for tamanho in config.TAMANHOS_grade:
        linhas, colunas = tamanho
        for num_threads in config.THREADS_LISTA:
            for rep in range(config.NUM_REPETICOES):
                nome = f"{versao}_L{linhas}x{colunas}_T{num_threads}_r{rep}"
                params = {
                    "linhas": linhas,
                    "colunas": colunas,
                    "geracoes": config.GERACOES,
                    "percentual_espalhadores": config.PERCENTUAL_ESPALHADORES,
                    "limiar_convencimento": config.LIMIAR_CONVENCIMENTO,
                    "semente": config.SEMENTE,
                    "num_threads": num_threads,
                }
                cenarios.append((nome, params))
    return cenarios


def rodar_cenario(versao_fn, nome: str, params: dict) -> dict:
    """Roda 1 cenario, retorna linha CSV."""
    try:
        res = versao_fn(**params)
        return {
            "cenario": nome,
            "status": "ok",
            "tempo_total": res["tempo_total"],
            "geracoes_rodadas": res["geracoes_rodadas"],
            "espalhador_final": res["contagens"][-1]["espalhador"],
            **params,
        }
    except Exception as e:
        return {
            "cenario": nome,
            "status": f"erro: {e}",
            "tempo_total": None,
            **params,
        }


def salvar_csv(linhas: list, caminho: str):
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    if not linhas:
        return
    campos = list(linhas[0].keys())
    with open(caminho, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--versoes", nargs="+", default=["sequencial"],
                    choices=["sequencial", "paralelo", "distribuido"])
    ap.add_argument("--tudo", action="store_true", help="roda todas detectadas")
    ap.add_argument("--saida", default=config.ARQUIVO_RESULTADOS)
    args = ap.parse_args()

    registrar_versoes()

    if args.tudo:
        args.versoes = list(VERSOES_DISPONIVEIS.keys())

    todas_linhas = []
    for nome_versao in args.versoes:
        if nome_versao not in VERSOES_DISPONIVEIS:
            print(f"[skip] {nome_versao} nao disponivel (modulo nao encontrado)")
            continue
        fn = VERSOES_DISPONIVEIS[nome_versao]
        cenarios = gerar_cenarios(nome_versao)
        print(f"[run] {nome_versao}: {len(cenarios)} cenarios")
        for nome_cen, params in cenarios:
            linha = rodar_cenario(fn, nome_cen, params)
            linha["versao"] = nome_versao
            todas_linhas.append(linha)
            status = linha.get("status", "?")
            t = linha.get("tempo_total")
            t_str = f"{t:.4f}s" if isinstance(t, (int, float)) else "n/a"
            print(f"  {nome_cen} -> {status} ({t_str})")

    salvar_csv(todas_linhas, args.saida)
    print(f"\n[ok] {len(todas_linhas)} linhas salvas em {args.saida}")


if __name__ == "__main__":
    main()