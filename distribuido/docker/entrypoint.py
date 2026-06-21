"""
Entry point do container. Decide se eh master ou worker baseado em env vars.
- ROLE=master: roda servidor.py (coordenador)
- ROLE=worker: roda cliente.py (worker)
"""

import os
import subprocess
import sys


def main() -> int:
    role = os.environ.get("ROLE", "master").lower()
    master_host = os.environ.get("MASTER_HOST", "master")
    master_port = os.environ.get("MASTER_PORT", "50000")

    if role == "worker":
        # worker conecta no master
        cmd = [
            sys.executable, "-m", "distribuido.cliente",
            "--host", master_host,
            "--porta", master_port,
        ]
    else:
        # master roda coordenador
        num_workers = os.environ.get("NUM_WORKERS", "2")
        host = os.environ.get("HOST", "0.0.0.0")
        porta = master_port

        cmd = [
            sys.executable, "-m", "distribuido.servidor",
            "--workers", num_workers,
            "--host", host,
            "--porta", porta,
        ]

    return subprocess.call(cmd)


if __name__ == "__main__":
    sys.exit(main())