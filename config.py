"""
Constantes compartilhadas por todas as versoes.
Sequencial, paralelo e distribuido importam daqui.
Benchmark sweep valores tambem.
"""

# --- cenario default ---
LINHAS = 316
COLUNAS = 316
GERACOES = 50
PERCENTUAL_ESPALHADORES = 0.05
LIMIAR_CONVENCIMENTO = 3
SEMENTE = 42

# --- paralelo ---
NUM_THREADS = 4

# --- distribuido ---
NUM_WORKERS = 2
HOST = "127.0.0.1"
PORTA = 50000

# --- benchmark sweep ---
TAMANHOS_grade = [(100, 100), (316, 316), (500, 500)]
GERACOES_LISTA = [20, 50]
THREADS_LISTA = [1, 2, 4, 8]
WORKERS_LISTA = [1, 2, 4]
NUM_REPETICOES = 3

# --- paths ---
DIRETORIO_RESULTADOS = "resultados"
ARQUIVO_RESULTADOS = "resultados/benchmark.csv"