"""
Coordenador do distrib. Implementa interface.executar.

Spawna N workers via subprocess, divide grade em slabs, sincroniza halo
a cada geracao, junta resultados, retorna dict no formato do contrato.

Suporta load balancing dinamico: monitora tempos dos workers e spawna/mata
workers em runtime baseado em desbalanceamento.
"""

import socket
import subprocess
import sys
import time
from typing import List, Tuple, Optional, Dict

from base import criar_grade, contar_estados
from interface import validar_parametros
from .protocolo import enviar, receber
from .halo import dividir_grade, extrair_halo, juntar_slabs
from .config_dist import HOST, PORTA, NUM_WORKERS
from .load_balancer import LoadBalancer


# estado de 1 worker: socket + processo + slab atual
WorkerState = Tuple[socket.socket, subprocess.Popen, int, int]
#                                                        ^    ^
#                                                     i_start i_end


def _spawnar_worker(host: str, porta: int) -> subprocess.Popen:
    """Spawna 1 worker como subprocesso."""
    cmd = [
        sys.executable, "-m", "distribuido.cliente",
        "--host", str(host),
        "--porta", str(porta),
    ]
    return subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _aceitar_conexao(server_sock: socket.socket) -> socket.socket:
    """Master aceita 1 conexao. Bloqueia ate worker conectar."""
    conn, addr = server_sock.accept()
    return conn


def _enviar_geracao(
    worker_id: int,
    state: WorkerState,
    grade: list,
    linhas_total: int,
    limiar: int,
    num_gen: int,
) -> None:
    """Envia tarefa de geracao para 1 worker."""
    conn, _proc, i_start, i_end = state
    slab = [grade[i][:] for i in range(i_start, i_end + 1)]
    halo = extrair_halo(grade, i_start, i_end, linhas_total)
    msg = {
        "tipo": "geracao",
        "slab": slab,
        "halo": halo,
        "limiar_convencimento": limiar,
        "i_start": i_start,
        "i_end": i_end,
        "num_geracao": num_gen,
        "worker_id": worker_id,
    }
    enviar(conn, msg)


def _redistribuir_slabs(
    workers: Dict[int, WorkerState],
    num_workers: int,
    linhas: int,
) -> Dict[int, WorkerState]:
    """
    Recalcula faixas de linhas e atribui para workers existentes.
    Workers que sobrarem ficam com (0, -1) = sem slab.
    Workers que faltarem recebem None.
    """
    faixas = dividir_grade(linhas, num_workers)
    worker_ids = sorted(workers.keys())

    novos_workers = {}
    for wid, (i_start, i_end) in zip(worker_ids, faixas):
        conn, proc, _, _ = workers[wid]
        novos_workers[wid] = (conn, proc, i_start, i_end)

    return novos_workers


def _spawn_worker_runtime(
    workers: Dict[int, WorkerState],
    server_sock: socket.socket,
    host: str,
    porta: int,
    proximo_id: int,
) -> Tuple[Dict[int, WorkerState], int]:
    """Spawna novo worker, aceita conexao, adiciona ao pool. Retorna (workers, proximo_id+1)."""
    print(f"[master] SPAWN worker {proximo_id} (load balancer pediu)")
    proc = _spawnar_worker(host, porta)
    conn = _aceitar_conexao(server_sock)
    print(f"[master] worker {proximo_id} conectou")
    workers[proximo_id] = (conn, proc, 0, -1)  # slab sera definida na redistribuicao
    return workers, proximo_id + 1


def _kill_worker_runtime(
    workers: Dict[int, WorkerState],
    worker_id: int,
) -> Dict[int, WorkerState]:
    """Fecha conexao e mata processo de 1 worker."""
    print(f"[master] KILL worker {worker_id} (load balancer pediu)")
    conn, proc, _, _ = workers[worker_id]
    try:
        enviar(conn, {"tipo": "fim"})
    except (OSError, ConnectionError):
        pass
    try:
        conn.close()
    except OSError:
        pass
    proc.terminate()
    proc.wait(timeout=3)
    del workers[worker_id]
    return workers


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

    num_workers_inicial = kwargs.get("num_workers", NUM_WORKERS)
    host = kwargs.get("host", HOST)
    porta = kwargs.get("porta", PORTA)
    load_balance = kwargs.get("load_balance", False)
    lb_min = kwargs.get("lb_min_workers", 2)
    lb_max = kwargs.get("lb_max_workers", 8)
    lb_janela = kwargs.get("lb_janela", 3)
    lb_limiar = kwargs.get("lb_limiar", 1.5)

    # balancer opcional
    balancer = None
    if load_balance:
        balancer = LoadBalancer(
            min_workers=lb_min,
            max_workers=lb_max,
            janela=lb_janela,
            limiar_desbalanco=lb_limiar,
        )
        print(f"[master] load balancer ATIVO (min={lb_min}, max={lb_max})")

    # setup server socket
    server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server_sock.bind((host, porta))
    # backlog alto o suficiente pra receber workers novos durante sim
    server_sock.listen(max(lb_max, num_workers_inicial) + 4)
    print(f"[master] escutando em {host}:{porta}")

    # estado: {worker_id: (conn, proc, i_start, i_end)}
    workers: Dict[int, WorkerState] = {}
    proximo_worker_id = 0

    try:
        # spawn inicial
        print(f"[master] spawnando {num_workers_inicial} workers iniciais...")
        for _ in range(num_workers_inicial):
            proc = _spawnar_worker(host, porta)
            print(f"[master] esperando worker {proximo_worker_id}...")
            conn = _aceitar_conexao(server_sock)
            print(f"[master] worker {proximo_worker_id} conectou")
            workers[proximo_worker_id] = (conn, proc, 0, -1)
            if balancer is not None:
                balancer.adicionar_historico_worker(proximo_worker_id)
            proximo_worker_id += 1

        # distribui slabs iniciais
        workers = _redistribuir_slabs(workers, len(workers), linhas)

        # cria grade completa
        grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)

        tempos_por_geracao = []
        contagens = []
        tempo_comm_total = 0.0
        tempo_compute_total = 0.0
        eventos_lb = []  # historico de decisoes do load balancer

        try:
            for num_gen in range(geracoes):
                # envia geracao pra todos workers
                inicio_comm = time.perf_counter()
                for wid, state in workers.items():
                    if state[3] == -1:  # sem slab atribuido
                        continue
                    _enviar_geracao(wid, state, grade, linhas, limiar_convencimento, num_gen)

                # recebe resultados
                resultados_por_wid = {}
                tempo_compute_gen = 0.0
                for wid, state in workers.items():
                    if state[3] == -1:
                        continue
                    conn = state[0]
                    try:
                        res = receber(conn)
                        resultados_por_wid[wid] = res
                        tempo_compute_gen += res.get("tempo_compute", 0.0)
                        if balancer is not None:
                            balancer.registrar_tempo(wid, res.get("tempo_compute", 0.0))
                    except ConnectionError:
                        print(f"[master] worker {wid} desconectou")
                        resultados_por_wid[wid] = None

                fim_comm = time.perf_counter()
                tempo_comm = fim_comm - inicio_comm
                tempo_comm_total += tempo_comm
                tempo_compute_total += tempo_compute_gen

                # junta slabs na grade
                slabs_processadas = []
                for wid, res in resultados_por_wid.items():
                    if res is None:
                        continue
                    slabs_processadas.append((
                        res["i_start"],
                        res["i_end"],
                        res["nova_slab"],
                    ))
                if slabs_processadas:
                    grade = juntar_slabs(slabs_processadas, linhas)

                tempo_gen = tempo_comm + tempo_compute_gen
                tempos_por_geracao.append(tempo_gen)
                contagens.append(contar_estados(grade))

                print(
                    f"[master] gen {num_gen+1:03d} | "
                    f"workers: {len(workers)} | "
                    f"comm: {tempo_comm*1000:.2f}ms | "
                    f"compute: {tempo_compute_gen*1000:.2f}ms | "
                    f"total: {tempo_gen*1000:.2f}ms | "
                    f"I:{contagens[-1]['ignorante']:,} "
                    f"E:{contagens[-1]['espalhador']:,} "
                    f"N:{contagens[-1]['inativo']:,}"
                )

                # DECISAO LOAD BALANCER (depois de processar geracao)
                if balancer is not None:
                    acao = balancer.decidir_acao(len(workers))
                    if acao is not None:
                        tipo, info = acao
                        eventos_lb.append({"geracao": num_gen + 1, "tipo": tipo, "info": info})

                        if tipo == "spawn":
                            # divide slab do lento: 1 worker vira 2
                            workers, proximo_worker_id = _spawn_worker_runtime(
                                workers, server_sock, host, porta, proximo_worker_id,
                            )
                            balancer.adicionar_historico_worker(proximo_worker_id - 1)
                            workers = _redistribuir_slabs(workers, len(workers), linhas)
                            print(
                                f"[master] >>> LB DECISION: spawn (worker lento era {info['worker_lento_id']}, "
                                f"tempo {info['tempo_lento']*1000:.1f}ms vs media {info['media_cluster']*1000:.1f}ms)"
                            )
                        elif tipo == "kill":
                            wid_matar = info["worker_id"]
                            workers = _kill_worker_runtime(workers, wid_matar)
                            balancer.limpar_historico_worker(wid_matar)
                            workers = _redistribuir_slabs(workers, len(workers), linhas)
                            print(
                                f"[master] >>> LB DECISION: kill worker {wid_matar} "
                                f"(tempo {info['tempo']*1000:.1f}ms, media {info['media_cluster']*1000:.1f}ms)"
                            )

                if contagens[-1]["espalhador"] == 0:
                    print(f"[master] propagacao terminou, encerrando workers")
                    break

            # avisa workers que acabou
            for wid, state in workers.items():
                conn = state[0]
                try:
                    enviar(conn, {"tipo": "fim"})
                except (OSError, ConnectionError):
                    pass

        finally:
            for wid, state in workers.items():
                try:
                    state[0].close()
                except OSError:
                    pass
                state[1].wait(timeout=5)
                if state[1].returncode != 0:
                    stderr_out = state[1].stderr.read().decode(errors="replace") if state[1].stderr else ""
                    if stderr_out:
                        print(f"[master] worker {wid} stderr: {stderr_out}")

    finally:
        server_sock.close()

    return {
        "tempos_por_geracao": tempos_por_geracao,
        "contagens": contagens,
        "tempo_total": sum(tempos_por_geracao),
        "geracoes_rodadas": len(tempos_por_geracao),
        "metadata": {
            "versao": "distribuido",
            "num_workers_inicial": num_workers_inicial,
            "num_workers_final": len(workers),
            "host": host,
            "porta": porta,
            "tempo_comm_total": tempo_comm_total,
            "tempo_compute_total": tempo_compute_total,
            "load_balance": load_balance,
            "eventos_lb": eventos_lb,
        },
    }


if __name__ == "__main__":
    import config

    # defaults
    num_workers = NUM_WORKERS
    host = HOST
    porta = PORTA
    load_balance = False
    lb_min = 2
    lb_max = 8
    lb_janela = 3
    lb_limiar = 1.5

    # parsing manual de flags (sem argparse para manter simples)
    args = sys.argv[1:]
    if "--workers" in args:
        num_workers = int(args[args.index("--workers") + 1])
    if "--host" in args:
        host = args[args.index("--host") + 1]
    if "--porta" in args:
        porta = int(args[args.index("--porta") + 1])
    if "--lb" in args:
        load_balance = True
    if "--lb-min" in args:
        lb_min = int(args[args.index("--lb-min") + 1])
    if "--lb-max" in args:
        lb_max = int(args[args.index("--lb-max") + 1])
    if "--lb-janela" in args:
        lb_janela = int(args[args.index("--lb-janela") + 1])
    if "--lb-limiar" in args:
        lb_limiar = float(args[args.index("--lb-limiar") + 1])

    print(f"[master] config: workers={num_workers} lb={load_balance} "
          f"lb_min={lb_min} lb_max={lb_max} lb_janela={lb_janela} lb_limiar={lb_limiar}")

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
        load_balance=load_balance,
        lb_min_workers=lb_min,
        lb_max_workers=lb_max,
        lb_janela=lb_janela,
        lb_limiar=lb_limiar,
    )
    print(f"\n[master] tempo total: {res['tempo_total']:.4f}s")
    print(f"[master] geracoes: {res['geracoes_rodadas']}")
    print(f"[master] final: {res['contagens'][-1]}")
    print(f"[master] comm total: {res['metadata']['tempo_comm_total']:.4f}s")
    print(f"[master] compute total: {res['metadata']['tempo_compute_total']:.4f}s")
    print(f"[master] workers: {res['metadata']['num_workers_inicial']} -> {res['metadata']['num_workers_final']}")
    if res['metadata']['eventos_lb']:
        print(f"[master] eventos LB: {len(res['metadata']['eventos_lb'])}")
        for ev in res['metadata']['eventos_lb']:
            print(f"  gen {ev['geracao']}: {ev['tipo']}")