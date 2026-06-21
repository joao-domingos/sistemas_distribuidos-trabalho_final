"""
Coordenador do distrib. Implementa interface.executar.

Spawna N workers via subprocess, divide grade em slabs, sincroniza halo
a cada geracao, junta resultados, retorna dict no formato do contrato.
"""

import socket
import subprocess
import sys
import time
from typing import List, Tuple

from base import criar_grade, contar_estados
from interface import validar_parametros
from .protocolo import enviar, receber
from .halo import dividir_grade, extrair_halo, juntar_slabs
from .config_dist import HOST, PORTA, NUM_WORKERS


def _spawnar_workers(n: int, host: str, porta: int) -> List[subprocess.Popen]:
    """Spawna n clientes como subprocessos. Retorna lista de Popen."""
    workers = []
    for i in range(n):
        cmd = [
            sys.executable, "-m", "distribuido.cliente",
            "--host", str(host),
            "--porta", str(porta),
        ]
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        workers.append(proc)
    return workers


def _esperar_conexoes(server_sock: socket.socket, n: int) -> List[socket.socket]:
    """Master aceita n conexoes. Retorna lista de sockets (1 por worker)."""
    conexoes = []
    for i in range(n):
        print(f"[master] esperando worker {i+1}/{n}...")
        conn, addr = server_sock.accept()
        print(f"[master] worker {i+1} conectou de {addr}")
        conexoes.append(conn)
    return conexoes


def _broadcast(msg: dict, conexoes: List[socket.socket]) -> None:
    """Envia mesma msg pra todos os workers."""
    for conn in conexoes:
        enviar(conn, msg)


def _coletar(conexoes: List[socket.socket]) -> List[dict]:
    """Coleta 1 msg de cada worker. Bloqueia ate todos responderem."""
    respostas = []
    for i, conn in enumerate(conexoes):
        try:
            res = receber(conn)
            respostas.append(res)
        except ConnectionError:
            print(f"[master] worker {i} desconectou")
            respostas.append(None)
    return respostas


def executar(
    linhas: int,
    colunas: int,
    geracoes: int,
    percentual_espalhadores: float,
    limiar_convencimento: int,
    semente: int,
    **kwargs,
) -> dict:
    """Coordena workers, retorna dict no formato interface.executar."""
    validar_parametros(linhas, colunas, geracoes, percentual_espalhadores, limiar_convencimento)

    num_workers = kwargs.get("num_workers", NUM_WORKERS)
    host = kwargs.get("host", HOST)
    porta = kwargs.get("porta", PORTA)

    # setup server socket
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((host, porta))
    server_sock.listen(num_workers)
    print(f"[master] escutando em {host}:{porta}")

    # spawna workers (eles vao tentar conectar)
    print(f"[master] spawnando {num_workers} workers...")
    procs = _spawnar_workers(num_workers, host, porta)

    # aceita conexoes
    try:
        conexoes = _esperar_conexoes(server_sock, num_workers)
    finally:
        server_sock.close()

    # cria grade completa
    grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)

    # divide em slabs (ranges inclusivos de linhas)
    faixas = dividir_grade(linhas, num_workers)

    tempos_por_geracao = []
    contagens = []
    tempo_comm_total = 0.0
    tempo_compute_total = 0.0

    try:
        for num_gen in range(geracoes):
            # monta mensagem de geracao pra cada worker
            mensagens = []
            for i_start, i_end in faixas:
                slab = [grade[i][:] for i in range(i_start, i_end + 1)]
                halo = extrair_halo(grade, i_start, i_end, linhas)
                mensagens.append({
                    "tipo": "geracao",
                    "slab": slab,
                    "halo": halo,
                    "limiar_convencimento": limiar_convencimento,
                    "i_start": i_start,
                    "i_end": i_end,
                    "num_geracao": num_gen,
                })

            # envia tudo
            inicio_comm = time.perf_counter()
            for conn, msg in zip(conexoes, mensagens):
                enviar(conn, msg)

            # recebe resultados
            resultados = _coletar(conexoes)
            fim_comm = time.perf_counter()

            tempo_comm = fim_comm - inicio_comm
            tempo_comm_total += tempo_comm

            # junta slabs
            slabs_processadas = []
            tempo_compute_gen = 0.0
            for res in resultados:
                if res is None:
                    raise RuntimeError("worker desconectou durante geracao")
                slabs_processadas.append((
                    res["i_start"],
                    res["i_end"],
                    res["nova_slab"],
                ))
                tempo_compute_gen += res.get("tempo_compute", 0.0)

            tempo_compute_total += tempo_compute_gen

            grade = juntar_slabs(slabs_processadas, linhas)

            tempo_gen = tempo_comm + tempo_compute_gen
            tempos_por_geracao.append(tempo_gen)
            contagens.append(contar_estados(grade))

            print(
                f"[master] gen {num_gen+1:03d} | "
                f"comm: {tempo_comm*1000:.2f}ms | "
                f"compute: {tempo_compute_gen*1000:.2f}ms | "
                f"total: {tempo_gen*1000:.2f}ms | "
                f"I:{contagens[-1]['ignorante']:,} "
                f"E:{contagens[-1]['espalhador']:,} "
                f"N:{contagens[-1]['inativo']:,}"
            )

            if contagens[-1]["espalhador"] == 0:
                print(f"[master] propagacao terminou, encerrando workers")
                break

        # avisa workers que acabou
        _broadcast({"tipo": "fim"}, conexoes)

    finally:
        # fecha tudo
        for conn in conexoes:
            try:
                conn.close()
            except OSError:
                pass

        for proc in procs:
            proc.wait(timeout=5)
            if proc.returncode != 0:
                stderr = proc.stderr.read().decode(errors="replace") if proc.stderr else ""
                if stderr:
                    print(f"[master] worker stderr: {stderr}")

    return {
        "tempos_por_geracao": tempos_por_geracao,
        "contagens": contagens,
        "tempo_total": sum(tempos_por_geracao),
        "geracoes_rodadas": len(tempos_por_geracao),
        "metadata": {
            "versao": "distribuido",
            "num_workers": num_workers,
            "host": host,
            "porta": porta,
            "tempo_comm_total": tempo_comm_total,
            "tempo_compute_total": tempo_compute_total,
        },
    }


if __name__ == "__main__":
    import config

    # permite override via CLI
    num_workers = NUM_WORKERS
    host = HOST
    porta = PORTA
    if "--workers" in sys.argv:
        idx = sys.argv.index("--workers")
        num_workers = int(sys.argv[idx + 1])
    if "--host" in sys.argv:
        idx = sys.argv.index("--host")
        host = sys.argv[idx + 1]
    if "--porta" in sys.argv:
        idx = sys.argv.index("--porta")
        porta = int(sys.argv[idx + 1])

    res = executar(
        linhas=config.LINHAS,
        colunas=config.COLUNAS,
        geracoes=config.GERACOES,
        percentual_espalhadores=config.PERCENTUAL_ESPALHADORES,
        limiar_convencimento=config.LIMIAR_CONVENCIMENTO,
        semente=config.SEMENTE,
        num_workers=num_workers,
        host=host,
        porta=porta,
    )
    print(f"\n[master] tempo total: {res['tempo_total']:.4f}s")
    print(f"[master] geracoes: {res['geracoes_rodadas']}")
    print(f"[master] final: {res['contagens'][-1]}")
    print(f"[master] comm total: {res['metadata']['tempo_comm_total']:.4f}s")
    print(f"[master] compute total: {res['metadata']['tempo_compute_total']:.4f}s")