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
├── paralelo/
│   ├── __init__.py             # implementacao paralela com Threads
│   ├── __main__.py             # demo: python -m paralelo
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

### 3. `paralelo/__init__.py` — a implementacao de voces
Aqui a versao com threads foi implementada. O resto vem pronto.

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

## Estrategia implementada

1. `executar(...)` valida os parametros e cria a grade inicial com a mesma seed do sequencial.
2. A cada geracao, `proxima_geracao_paralela(...)` divide as linhas em faixas balanceadas.
3. Cada `threading.Thread` executa `_processar_faixa(...)` em um intervalo `[inicio, fim)`.
4. Todas as threads leem somente `grade_atual` e escrevem em linhas exclusivas de `nova_grade`.
5. O programa chama `join()` em todas as threads antes de trocar para a proxima geracao.
6. As contagens e os tempos seguem o mesmo contrato de `interface.py`.

## KISS — o que NAO fazer

- NAO mexam em `base/` (logica pura, deve ficar igual)
- NAO mexam em `interface.py` (contrato fixo)
- NAO mexam em `sequencial.py` (referencia)
- NAO mexam em `benchmark.py` (ele ja importa voces)
- NAO usem NumPy, Numba, Cython, etc (proibido pelo enunciado)
- NAO usem `multiprocessing` (enunciado pede threads)
- NAO usem bibliotecas de paralelizacao implicita (NumPy vetorizado, Numba, Cython, GPU etc.)

## O que PODE mexer

- `paralelo/__init__.py` (implementacao)
- `paralelo/__main__.py` (execucao direta)
- `paralelo/analise_paralelo.md` (criar)
- `resultados/` (CSV, plots gerados pelo benchmark)

## Restricoes do enunciado (copiadas)

- usar Threads (Python: `threading`)
- dividir processamento entre multiplas threads
- evitar race conditions
- paralelismo EXPLICITO no codigo (sem biblioteca magica)

## Validacao (sanity check)

```bash
python sequencial.py     # anota contagens finais
python -m paralelo       # contagens devem ser identicas
```

Se diferentes → bug logico (race condition, escrita fora do range, etc).

## Benchmark

```bash
python benchmark.py --versoes sequencial paralelo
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
