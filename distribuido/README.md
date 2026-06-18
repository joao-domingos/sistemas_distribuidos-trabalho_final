distribuido/README.md
# Distribuido — Guia do Par

Voces sao donos desta frente. Codigo + slides + bench + analise + refs.

## Objetivo

`distribuido/servidor.py` implementa `interface.executar` usando processos
distribuidos via sockets TCP. Dividir matriz entre N processos (workers),
sincronizar fronteiras (halo) entre processos a cada geracao.

## Restricoes (do enunciado)

- usar Sockets (ou RMI, mas sockets = mais simples em Python)
- dividir processamento entre multiplos processos/maquinas
- sincronizar fronteiras da matriz entre processos
- garantir consistencia das geracoes
- NUNCA usar paralelizacao implicita (NumPy etc)

## Como o codigo se encaixa no projeto

Ja existe:
- `config.py` → `NUM_WORKERS`, `HOST`, `PORTA`, tamanhos
- `interface.py` → contrato da fn `executar`
- `base/` → logica pura (NAO mexer)
- `sequencial.py` → referencia
- `benchmark.py` → ja importa `distribuido.servidor.executar` se existir

Voces escrevem APENAS arquivos em `distribuido/`:
- `servidor.py` → coordinator (implementa `interface.executar`)
- `cliente.py` → worker processado
- (opcional) `testes.py`

## Arquitetura recomendada (simples)

**Coordinator + N workers, mesmo host (multi-processo) ou multi-host.**

```
[Coordinator]                  [Worker 1]      [Worker 2]  ...
     |                              |               |
     |-- spawn workers (subproc) --|               |
     |-- send slab (rows slice) -->|               |
     |-- send halo borders ------->|               |
     |                              |--compute gen->|
     |<-- send result slab --------|               |
     |-- assemble full grid                        |
     |-- next gen: send halo again -------------->|
     |                                           |
     |-- final result --> return dict            |
```

**Detalhes:**
- `servidor.py` no `__main__` faz 2 coisas:
  1. Se chamado direto: spawna workers, age como coordinator
  2. Se chamado com flag `--worker`: age como worker (escuta socket)
- Coordinator cria N processos via `multiprocessing.Process` ou `subprocess`
- Workers conectam TCP no coordinator, recebem slab + params
- Cada geracao:
  1. Coordinator envia slab + halo rows (linhas extras acima/abaixo) para cada worker
  2. Workers computam `proxima_geracao` na slab usando halo como contexto
  3. Workers devolvem slab resultante
  4. Coordinator monta grade completa
- Halo sync garante vizinhaca Moore correta nas fronteiras

## Esqueleto

```python
# distribuido/servidor.py
import socket
import pickle
import struct
import sys
import time
import multiprocessing as mp

from base import criar_grade, contar_estados
from interface import validar_parametros
from .cliente import worker_loop  # se usar subproc

HOST = "127.0.0.1"
PORTA = 50000


def enviar(conn, obj):
    data = pickle.dumps(obj)
    conn.sendall(struct.pack("!I", len(data)) + data)


def receber(conn):
    raw = conn.recv(4)
    n = struct.unpack("!I", raw)[0]
    data = b""
    while len(data) < n:
        data += conn.recv(n - len(data))
    return pickle.loads(data)


def executar(linhas, colunas, geracoes, percentual_espalhadores,
             limiar_convencimento, semente, **kwargs):
    validar_parametros(...)
    num_workers = kwargs.get("num_workers", 2)
    host = kwargs.get("host", HOST)
    porta = kwargs.get("porta", PORTA)

    # 1. criar grade completa (coord)
    grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)

    # 2. spawn workers (subprocess ou conectar workers ja rodando)
    ...

    # 3. loop geracoes: split grade, send slab+halo, recv slab, merge
    tempos = []
    contagens = []
    for _ in range(geracoes):
        slabs = split grade em N partes
        halo = extrai linhas de fronteira

        inicio = time.perf_counter()
        for worker, slab_data in zip(workers, slabs):
            enviar(worker, {"grade": slab, "halo": halo, ...})
        novos_slabs = [receber(w) for w in workers]
        grade = merge novos_slabs
        fim = time.perf_counter()

        tempos.append(fim - inicio)
        contagens.append(contar_estados(grade))
        if contagens[-1]["espalhador"] == 0:
            break

    return {
        "tempos_por_geracao": tempos,
        "contagens": contagens,
        "tempo_total": sum(tempos),
        "geracoes_rodadas": len(tempos),
        "metadata": {"versao": "distribuido", "num_workers": num_workers},
    }


if __name__ == "__main__":
    if "--worker" in sys.argv:
        worker_loop()  # em cliente.py
    else:
        import config
        res = executar(
            linhas=config.LINHAS, colunas=config.COLUNAS,
            geracoes=config.GERACOES,
            percentual_espalhadores=config.PERCENTUAL_ESPALHADORES,
            limiar_convencimento=config.LIMIAR_CONVENCIMENTO,
            semente=config.SEMENTE,
            num_workers=config.NUM_WORKERS,
        )
        print(f"Tempo total: {res['tempo_total']:.4f}s")
        print(f"Geracoes: {res['geracoes_rodadas']}")
```

```python
# distribuido/cliente.py
import socket
import pickle
from base import proxima_geracao

def worker_loop(host, porta):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect((host, porta))
    # loop: receber slab+halo, computar, devolver slab
    ...
```

## O que voces entregam

1. **`distribuido/servidor.py`** + **`distribuido/cliente.py`** funcionando, segue `interface.executar`
2. **Validacao logica:** rodar com `semente` fixa, comparar contagens finais com `sequencial.py`. Devem ser IGUAIS.
3. **`analise_distribuido.md`** neste dir:
   - speedup vs sequencial (1, 2, 4 workers)
   - eficiencia
   - **custo de comunicacao** (pickle overhead, latencia TCP)
   - gargalos (serializacao, sync barrier, halo size)
   - limitacoes (GIL nao aplica — sao processos separados)
   - grafico (opcional)
4. **Refs bibliograficas** (papers sobre distributed cellular automata, MPI, halo exchange)
5. **(Opcional) 1 melhoria:** reducao de comunicacao (overlap compute/comm)? Async halo? Multi-host?

## Como testar rapido

```bash
# sequencial vs distribuido — devem dar mesmo resultado final
python3 sequencial.py
python3 -m distribuido.servidor   # roda coord + spawna workers

# benchmark
python3 benchmark.py --tudo
cat resultados/benchmark.csv
```

## Single-host vs multi-host

**Mais simples:** tudo no mesmo host, coordinator spawna workers como subprocess. Atende "processos separados". Multi-host = deploy extra, nao obrigatorio pelo enunciado se interpretado como "processos".

**Bonus:** rodar 1 worker em outra maquina (ssh + script). Docs como fazer.

## Halo sync — por que importa

Cada worker so tem parte da grade. Pra computar `proxima_geracao` Moore, worker precisa de 1 linha acima e 1 abaixo da sua slab (caso nao seja borda da grade). Coordinator envia essas linhas extras junto. Worker usa halo como "vizinhos" mas NAO inclui halo no resultado (so suas linhas).

```
[--- halo top ---]
[--- worker 1 ---]
[--- halo entre ---]
[--- worker 2 ---]
[--- halo bot ---]
```

## Prazo

- Dia 1-2: socket basics, 1 worker funcionando
- Dia 3: N workers + halo sync
- Dia 4: testes + benchmark
- Dia 5-6: analise + slides
- Dia 7: melhoria (opcional) + integrar + ensaiar

## Duvidas

Pergunta no grupo.