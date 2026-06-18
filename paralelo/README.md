# Paralelo — Cenario + Guia

Voces vao trabalhar neste projeto. Antes de codar, entendam o cenario.

## O projeto (estrutura)

```
trabalho_final/
├── FakeNews.py                 # original do professor, NAO mexer
├── FakeNews_with_config.py     # demo visual, NAO mexer
├── config.py                   # constantes compartilhadas
├── interface.py                # contrato (forma da fn executar)
├── base/                       # logica pura reutilizavel
│   ├── grade.py                # criar_grade, contar_estados
│   └── regra.py                # proxima_geracao, contar_vizinhos_espalhadores
├── sequencial.py               # baseline (1 thread) — JA PRONTO
├── benchmark.py                # runner de testes — JA PRONTO
├── paralelo.py                 # <-- VOCES ESCREVEM AQUI
├── paralelo/
│   ├── README.md               # este arquivo
│   └── analise_paralelo.md     # <-- VOCES ESCREVEM (analise + refs)
├── distribuido/                # outro par trabalha aqui
├── slides/                     # PDF final vai aqui
└── resultados/                 # CSV e graficos do benchmark
```

## As 3 camadas (mentalidade KISS)

### 1. `base/` — caixa de ferramentas
Funcoes pequenas, puras, testaveis. Ninguem paraleliza aqui.
Ja existem. Voces IMPORTAM, nao reescrevem.

```python
from base import criar_grade, contar_estados, proxima_geracao
```

### 2. `interface.py` — contrato
Define a funcao `executar(...)` que toda versao implementa. E o que
o `benchmark.py` chama. Voces seguem essa forma.

```python
def executar(linhas, colunas, geracoes, percentual_espalhadores,
             limiar_convencimento, semente, **kwargs) -> dict:
    # retorna: tempos_por_geracao, contagens, tempo_total,
    #          geracoes_rodadas, metadata
```

### 3. `paralelo.py` — a implementacao de voces
Aqui voces usam threads. So isso. Resto vem pronto.

## O cenario de voces

**Entrada:** grade NxN, fracao de espalhadores, limiar de convencimento.
**Processamento:** cada geracao, todas as celulas decidem seu proximo estado.
**Saida:** dict com tempos e contagens por geracao.

**Como paralelizar (forma simples):**
- Cada thread cuida de um pedaco (linhas)
- Threads leem a grade inteira, escrevem so no pedaco delas
- Sem Lock porque cada uma escreve em lugar diferente
- Espera todas terminarem → proxima geracao

## Por que isso funciona (sem race condition)

Imagine 2 threads, grade 4 linhas:
- Thread A: linhas 0-1
- Thread B: linhas 2-3

Ambas leem `grade[i][j-1]`, `grade[i-1][j]`, etc. (vizinhos Moore)
de QUALQUER linha (ate da outra thread).
**MAS** escrevem so em `nova_grade[0-1][*]` ou `nova_grade[2-3][*]`.
Ninguem mexe na area da outra. Zero conflito.

## Estrategia passo a passo

1. **Olhem `sequencial.py`** — vejam a estrutura basica (loop, tempo, return).
2. **Copiem a estrutura**, troquem o corpo do loop por:
   - Criar `nova_grade` (copia)
   - Dividir linhas em N faixas
   - Criar N threads, cada uma processa sua faixa
   - `thread.start()` em todas
   - `thread.join()` em todas (espera)
   - Trocar `grade = nova_grade`
3. **Validem:** mesmo seed → mesmas contagens finais que `sequencial.py`.
4. **Meçam:** `benchmark.py --tudo` → CSV em `resultados/`.

## KISS — o que NAO fazer

- NAO mexam em `base/` (logica pura, deve ficar igual)
- NAO mexam em `interface.py` (contrato fixo)
- NAO mexam em `sequencial.py` (referencia)
- NAO mexam em `benchmark.py` (ele ja importa voces)
- NAO usem NumPy, Numba, Cython, etc (proibido pelo enunciado)
- NAO usem `multiprocessing` (enunciado pede threads)
- NAO criem arquivos extras sem avisar (1 arquivo `paralelo.py` na raiz)

## O que PODE mexer

- `paralelo.py` (criar/editar, raiz)
- `paralelo/analise_paralelo.md` (criar)
- `resultados/` (CSV, plots gerados pelo benchmark)

## Restricoes do enunciado (copiadas)

- usar Threads (Python: `threading`)
- dividir processamento entre multiplas threads
- evitar race conditions
- paralelismo EXPLICITO no codigo (sem biblioteca magica)

## Esqueleto (copiem e preencham)

```python
# paralelo.py
import threading
import time

from base import criar_grade, contar_estados, proxima_geracao
from interface import validar_parametros


def _worker(grade, nova_grade, i_start, i_end, limiar_convencimento, colunas):
    """Processa linhas [i_start, i_end) da grade. Escreve em nova_grade."""
    # escreva aqui a logica (igual proxima_geracao, mas por faixa)
    pass


def executar(linhas, colunas, geracoes, percentual_espalhadores,
             limiar_convencimento, semente, **kwargs):
    validar_parametros(linhas, colunas, geracoes,
                       percentual_espalhadores, limiar_convencimento)
    num_threads = kwargs.get("num_threads", 4)

    grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)
    tempos = []
    contagens = []

    for _ in range(geracoes):
        # 1. copia da grade para escrita
        nova_grade = [linha[:] for linha in grade]

        # 2. divide linhas em N faixas
        tamanhos_faixas = ...
        # dica: lista de (inicio, fim) para cada thread

        # 3. cria e inicia threads
        threads = []
        for i_start, i_end in tamanhos_faixas:
            t = threading.Thread(
                target=_worker,
                args=(grade, nova_grade, i_start, i_end,
                      limiar_convencimento, colunas),
            )
            threads.append(t)

        inicio = time.perf_counter()
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        fim = time.perf_counter()

        # 4. troca grade
        grade = nova_grade
        tempos.append(fim - inicio)
        contagens.append(contar_estados(grade))

        if contagens[-1]["espalhador"] == 0:
            break

    return {
        "tempos_por_geracao": tempos,
        "contagens": contagens,
        "tempo_total": sum(tempos),
        "geracoes_rodadas": len(tempos),
        "metadata": {"versao": "paralelo", "num_threads": num_threads},
    }


if __name__ == "__main__":
    import config
    res = executar(
        linhas=config.LINHAS, colunas=config.COLUNAS,
        geracoes=config.GERACOES,
        percentual_espalhadores=config.PERCENTUAL_ESPALHADORES,
        limiar_convencimento=config.LIMIAR_CONVENCIMENTO,
        semente=config.SEMENTE,
        num_threads=config.NUM_THREADS,
    )
    print(f"Tempo total: {res['tempo_total']:.4f}s")
    print(f"Geracoes: {res['geracoes_rodadas']}")
    print(f"Final: {res['contagens'][-1]}")
```

## Validacao (sanity check)

```bash
python3 sequencial.py    # anota contagens finais
python3 paralelo.py      # contagens devem ser identicas
```

Se diferentes → bug logico (race condition, escrita fora do range, etc).

## Benchmark

```bash
python3 benchmark.py --tudo
cat resultados/benchmark.csv
```

CSV tem colunas: `cenario, status, tempo_total, geracoes_rodadas, ...`
Usem esses dados pra preencher `analise_paralelo.md`.

## GIL — atencao

Python tem GIL → `threading` NAO paraleliza CPU puro.
Speedup pode ser ~1.0 ou pior. **Esperado.** Documentem no slide:
"threading cumpre requisito, GIL documentado como limitacao, comparamos
speedup mesmo assim pra mostrar o impacto".

Nao tentem contornar (multiprocessing fere enunciado).

## Prazo sugerido

- Dia 1: ler este README + sequencial.py + base/regra.py
- Dia 2: implementar row-strip, validar vs sequencial
- Dia 3: testar com N=1,2,4,8 threads, gerar CSV
- Dia 4-5: analise_paralelo.md (speedup, eficiencia, graficos)
- Dia 6: slides desta parte
- Dia 7: ensaiar

## Duvidas

Pergunta no grupo.