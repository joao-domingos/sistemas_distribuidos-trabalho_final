"""Worker do distrib. Conecta no master, recebe slab+halo, computa, devolve."""

import socket
import sys
import time

from base.regra import IGNORANTE, ESPALHADOR, INATIVO
from .protocolo import enviar, receber
from .config_dist import HOST, PORTA


def _computar_geracao(slab: list, halo: dict, limiar: int) -> list:
    """
    Aplica a regra de propagacao na slab.

    slab: list[list[int]] com [i_start..i_end] linhas da grade.
    halo: {"top": list|None, "bot": list|None} linhas extras vizinhas.
    limiar: minimo de vizinhos espalhadores para convencer ignorante.

    Returns: nova slab (mesmo tamanho).
    """
    i_start_global = 0  # usado para calcular vizinhos com halo
    linhas_slab = len(slab)
    colunas = len(slab[0]) if linhas_slab > 0 else 0

    # monta grade "estendida" com halo pra calcular Moore corretamente
    if halo["top"] is not None:
        grade_estendida = [halo["top"]] + slab
        offset = 1
    else:
        grade_estendida = list(slab)
        offset = 0

    if halo["bot"] is not None:
        grade_estendida = grade_estendida + [halo["bot"]]
        tem_bot = True
    else:
        tem_bot = False

    nova_slab = [linha[:] for linha in slab]

    for i_local in range(linhas_slab):
        i_global_estendido = i_local + offset
        for j in range(colunas):
            estado = slab[i_local][j]

            if estado == IGNORANTE:
                # conta vizinhos na grade estendida
                vizinhos = 0
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        if di == 0 and dj == 0:
                            continue
                        ni = i_global_estendido + di
                        nj = j + dj
                        if 0 <= ni < len(grade_estendida) and 0 <= nj < colunas:
                            if grade_estendida[ni][nj] == ESPALHADOR:
                                vizinhos += 1
                if vizinhos >= limiar:
                    nova_slab[i_local][j] = ESPALHADOR

            elif estado == ESPALHADOR:
                nova_slab[i_local][j] = INATIVO
            # INATIVO -> INATIVO (ja copiado)

    return nova_slab


def executar_cliente(host: str = HOST, porta: int = PORTA) -> None:
    """
    Loop principal do worker. Conecta no master, processa geracoes ate desconectar.
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    print(f"[worker {sock.getsockname()}] conectando em {host}:{porta}...")
    sock.connect((host, porta))
    print(f"[worker] conectado")

    try:
        while True:
            # recebe tarefa do master
            try:
                msg = receber(sock)
            except ConnectionError:
                print(f"[worker] master desconectou, encerrando")
                break

            if msg is None or msg.get("tipo") == "fim":
                print(f"[worker] recebeu fim, encerrando")
                break

            if msg.get("tipo") != "geracao":
                print(f"[worker] msg desconhecida: {msg}, ignorando")
                continue

            slab = msg["slab"]
            halo = msg["halo"]
            limiar = msg["limiar_convencimento"]
            i_start = msg["i_start"]
            i_end = msg["i_end"]
            num_geracao = msg.get("num_geracao", -1)

            # computa nova geracao
            inicio = time.perf_counter()
            nova_slab = _computar_geracao(slab, halo, limiar)
            tempo_compute = time.perf_counter() - inicio

            # devolve resultado
            resposta = {
                "tipo": "resultado",
                "i_start": i_start,
                "i_end": i_end,
                "nova_slab": nova_slab,
                "tempo_compute": tempo_compute,
                "num_geracao": num_geracao,
            }
            enviar(sock, resposta)

    finally:
        sock.close()
        print(f"[worker] socket fechado")


if __name__ == "__main__":
    # permite override via CLI: python3 -m distribuido.cliente --host X --porta Y
    host = HOST
    porta = PORTA
    if "--host" in sys.argv:
        idx = sys.argv.index("--host")
        host = sys.argv[idx + 1]
    if "--porta" in sys.argv:
        idx = sys.argv.index("--porta")
        porta = int(sys.argv[idx + 1])
    executar_cliente(host, porta)