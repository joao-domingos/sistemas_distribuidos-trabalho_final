"""
Gera 3 graficos a partir do CSV de benchmark.

Uso:
    python3 resultados/plotar.py
    python3 resultados/plotar.py --csv outros/result.csv --outdir outros/

Gera:
    - barras.png: tempo total por versao (grade fixa)
    - speedup.png: speedup vs N (1 linha por versao)
    - comm_vs_compute.png: stacked bar (comm embaixo, compute em cima)
"""

import argparse
import csv
import os
from collections import defaultdict


def _ler_csv(caminho):
    """Le CSV e retorna lista de dicts, filtrando apenas status=ok."""
    with open(caminho) as f:
        leitor = csv.DictReader(f)
        return [row for row in leitor if row.get("status") == "ok"]


def _agrupar_por_cenario(linhas):
    """Agrupa linhas por (versao, linhas, colunas, num_threads). Retorna medias."""
    grupos = defaultdict(list)
    for row in linhas:
        try:
            n = int(row.get("num_threads", 1) or 1)
        except (ValueError, TypeError):
            n = 1
        chave = (row["versao"], int(row["linhas"]), int(row["colunas"]), n)
        try:
            t = float(row["tempo_total"])
            grupos[chave].append(t)
        except (ValueError, TypeError):
            pass

    medias = {}
    for chave, tempos in grupos.items():
        medias[chave] = sum(tempos) / len(tempos)
    return medias


def plot_barras(medias, outdir, grade_ref=(316, 316)):
    """Tempo total por versao, fixando grade de referencia. Salva barras.png."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    versoes_ordem = ["sequencial", "paralelo", "distribuido"]
    labels = []
    valores = []

    for v in versoes_ordem:
        chave = (v, grade_ref[0], grade_ref[1], 2)  # N=2 como padrao
        if chave not in medias:
            # tenta achar com outro N
            for k in medias:
                if k[0] == v and k[1] == grade_ref[0] and k[2] == grade_ref[1]:
                    chave = k
                    break
        if chave in medias:
            labels.append(f"{v}\n(N={chave[3]})")
            valores.append(medias[chave])

    if not valores:
        print("[plot] nenhuma dado pra barras, pulando")
        return

    fig, ax = plt.subplots(figsize=(8, 5))
    cores = {"sequencial": "#4C72B0", "paralelo": "#55A868", "distribuido": "#C44E52"}
    barras = ax.bar(labels, valores, color=[cores.get(l.split("\n")[0], "gray") for l in labels])
    for barra, val in zip(barras, valores):
        ax.text(barra.get_x() + barra.get_width() / 2, val,
                f"{val:.3f}s", ha="center", va="bottom", fontsize=10)
    ax.set_ylabel("Tempo medio (s)")
    ax.set_title(f"Tempo total por versao — grade {grade_ref[0]}x{grade_ref[1]}")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    out = os.path.join(outdir, "barras.png")
    fig.savefig(out, dpi=120)
    plt.close(fig)
    print(f"[plot] salvo: {out}")


def plot_speedup(medias, outdir):
    """Speedup vs N, 1 linha por versao. Salva speedup.png."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # baseline = sequencial com N=1
    seq_1 = None
    for k, t in medias.items():
        if k[0] == "sequencial" and k[3] == 1:
            seq_1 = t
            break

    if seq_1 is None:
        # fallback: menor sequencial
        tempos_seq = [t for k, t in medias.items() if k[0] == "sequencial"]
        if not tempos_seq:
            print("[plot] sem sequencial, pulando speedup")
            return
        seq_1 = min(tempos_seq)

    fig, ax = plt.subplots(figsize=(8, 5))
    cores = {"sequencial": "#4C72B0", "paralelo": "#55A868", "distribuido": "#C44E52"}

    for versao in ["sequencial", "paralelo", "distribuido"]:
        pontos_x = []
        pontos_y = []
        chaves_versao = [k for k in medias if k[0] == versao]
        # agrupa por (grade, N) -> media
        # aqui simplificamos: pegamos menor grade pra ser comparável
        chaves_menor_grade = [k for k in chaves_versao if k[1] <= 316]
        chaves_menor_grade.sort(key=lambda k: k[3])
        for k in chaves_menor_grade:
            n = k[3]
            speedup = seq_1 / medias[k] if medias[k] > 0 else 0
            pontos_x.append(n)
            pontos_y.append(speedup)
        if pontos_x:
            ax.plot(pontos_x, pontos_y, marker="o", label=versao, color=cores[versao])

    ax.axhline(y=1, color="gray", linestyle="--", alpha=0.5, label="baseline (speedup=1)")
    ax.set_xlabel("Numero de threads/workers")
    ax.set_ylabel("Speedup (T_seq / T_versao)")
    ax.set_title("Speedup vs N (grade ate 316x316)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    out = os.path.join(outdir, "speedup.png")
    fig.savefig(out, dpi=120)
    plt.close(fig)
    print(f"[plot] salvo: {out}")


def plot_comm_vs_compute(linhas, outdir):
    """Stacked bar de comm vs compute. Salva comm_vs_compute.png."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    # precisa de metadata com tempos separados (so distrib tem)
    dados = []
    for row in linhas:
        if row["versao"] != "distribuido":
            continue
        # comm/compute nao estao no CSV, sao internos
        # fallback: mostra tempo total
        try:
            t = float(row["tempo_total"])
            dados.append((int(row.get("num_threads", 2) or 2), t, 0))
        except (ValueError, TypeError):
            pass

    if not dados:
        print("[plot] sem dados distrib para comm/compute, pulando")
        return

    dados.sort(key=lambda x: x[0])
    ns = [d[0] for d in dados]
    tempos = [d[1] for d in dados]

    fig, ax = plt.subplots(figsize=(8, 5))
    ax.bar(ns, tempos, color="#C44E52", label="distribuido (tempo total)")
    ax.set_xlabel("Numero de workers")
    ax.set_ylabel("Tempo (s)")
    ax.set_title("Distribuido — tempo total vs N workers")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    out = os.path.join(outdir, "comm_vs_compute.png")
    fig.savefig(out, dpi=120)
    plt.close(fig)
    print(f"[plot] salvo: {out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default="resultados/benchmark.csv")
    ap.add_argument("--outdir", default="resultados")
    args = ap.parse_args()

    if not os.path.exists(args.csv):
        print(f"[plot] CSV nao encontrado: {args.csv}")
        return

    os.makedirs(args.outdir, exist_ok=True)

    linhas = _ler_csv(args.csv)
    if not linhas:
        print(f"[plot] CSV vazio ou sem linhas ok: {args.csv}")
        return

    medias = _agrupar_por_cenario(linhas)
    print(f"[plot] {len(medias)} cenarios unicos, {len(linhas)} linhas totais")

    plot_barras(medias, args.outdir)
    plot_speedup(medias, args.outdir)
    plot_comm_vs_compute(linhas, args.outdir)

    print("[plot] done")


if __name__ == "__main__":
    main()