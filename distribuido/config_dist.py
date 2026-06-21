"""Defaults do distrib. Lidos de config.py raiz, podem ser sobrescritos."""

import config as config_global

HOST = config_global.HOST
PORTA = config_global.PORTA
NUM_WORKERS = config_global.NUM_WORKERS

TAMANHO_BUFFER = 4096
PROTOCOLO = "pickle"