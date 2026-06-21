"""Send/recv helpers. Framing: 4 bytes big-endian length + pickle payload."""

import pickle
import struct
import socket

from .config_dist import TAMANHO_BUFFER


def enviar(conn: socket.socket, obj) -> None:
    """Serializa obj e envia via conn. Bloqueante."""
    payload = pickle.dumps(obj)
    tamanho = struct.pack("!I", len(payload))
    conn.sendall(tamanho + payload)


def receber(conn: socket.socket):
    """Recebe obj de conn. Bloqueante ate mensagem completa."""
    raw = _recv_exato(conn, 4)
    tamanho = struct.unpack("!I", raw)[0]
    payload = _recv_exato(conn, tamanho)
    return pickle.loads(payload)


def _recv_exato(conn: socket.socket, n: int) -> bytes:
    """Le exatamente n bytes de conn. TCP pode retornar parcial."""
    buf = b""
    while len(buf) < n:
        chunk = conn.recv(min(n - len(buf), TAMANHO_BUFFER))
        if not chunk:
            raise ConnectionError("conexao fechada prematuramente")
        buf += chunk
    return buf