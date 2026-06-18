# Paralelo — Guia do Par

Voces sao donos desta frente. Codigo + slides + bench + analise + refs.

## Objetivo

`paralelo.py` (na raiz do projeto) implementa `interface.executar` usando
threads. Dividir matriz entre N threads, sem race condition.

## Restricoes (do enunciado)

- usar Threads (Python: `threading`)
- dividir processamento entre multiplas threads
- evitar race conditions
- NUNCA usar NumPy, Pandas, Numba, Cython, GPU/CUDA, frameworks paralelos
- paralelismo deve ser EXPLICITO no codigo

## Como o codigo se encaixa no projeto

Ja existe tudo isso, NAO recriar:
- `config.py` → constantes (`NUM_THREADS`, tamanhos, etc)
- `interface.py` → contrato da fn `executar`
- `base/` → logica pura (`criar_grade`, `contar_estados`, `proxima_geracao`, `contar_vizinhos_espalhadores`)
- `sequencial.py` → referencia, olhe a estrutura
- `benchmark.py` → ja importa `paralelo.executar` automaticamente

Voces escrevem APENAS `paralelo.py` na raiz.

## Estrategia recomendada (simples)

**Row-strip partition:**
- Divide linhas da grade em N faixas contiguas
- Cada thread recebe `[i_start, i_end)`
- Thread le vizinhos da grade ANTERIOR (todos), escreve so nas suas linhas
- Como cada thread escreve em linhas distintas → ZERO race condition
- Sem Lock necessario

**Por que funciona:** vizinhaca de Moore precisa ler vizinhos das
faixas vizinhas, mas so LE (no inicio da geracao, antes de qualquer write).
Apos todas threads terminarem → sincroniza (join) → proxima geracao.

## Esqueleto

```python
# paralelo.py
import threading
import time
from base import criar_grade, contar_estados, proxima_geracao
from interface import validar_parametros


def _worker(grade, nova_grade, i_start, i_end, limiar):
    for i in range(i_start, i_end):
        for j in range(len(grade[0])):
            # mesma logica de proxima_geracao, porem so nas linhas [i_start, i_end)
            ...


def executar(linhas, colunas, geracoes, percentual_espalhadores,
             limiar_convencimento, semente, **kwargs):
    validar_parametros(...)
    num_threads = kwargs.get("num_threads", 4)

    grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)
    tempos = []
    contagens = []

    for _ in range(geracoes):
        nova_grade = [linha[:] for linha in grade]  # ou deepcopy
        faixas = split faixas de linhas em N partes

        inicio = time.perf_counter()
        threads = [Thread(target=_worker, args=(grade, nova_grade, ...)) for ...]
        for t in threads: t.start()
        for t in threads: t.join()
        fim = time.perf_counter()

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
```

## O que voces entregam

1. **`paralelo.py`** funcionando, segue `interface.executar`
2. **Validacao logica:** rodar com `semente` fixa, comparar resultado final
   (contagens) com `sequencial.py`. Devem ser IGUAIS.
3. **`analise_paralelo.md`** neste dir:
   - speedup vs sequencial (1, 2, 4, 8 threads)
   - eficiencia
   - gargalos (GIL do Python, sincronizacao, overhead de criacao de threads)
   - quando paralelismo ajuda vs nao ajuda
   - grafico (opcional, mas impressiona)
4. **Refs bibliograficas** (papers sobre GIL, thread pool, race conditions)
5. **(Opcional) 1 melhoria:** influenciadores? probabilistico? Load balance dinamico?
   Cada uma = +0.5 na nota.

## Como testar rapido

```bash
# sanity check
python3 sequencial.py
python3 paralelo.py  # se adicionar __main__ igual sequencial.py

# benchmark integrado
python3 benchmark.py --tudo
cat resultados/benchmark.csv
```

## Atencao GIL

Python tem GIL → threads nao paralelizam CPU-bound puro. Duas saidas:
- usar `proxima_geracao` direto → speedup baixo/zero (esperado, documentar)
- usar `multiprocessing` em vez de `threading` → contorno GIL, mas nao atende enunciado ("threads")
- manter `threading` mesmo assim, justificar no slide: "cumpre requisito do enunciado, GIL documentado como limitacao" → isso conta na analise de gargalos

**Recomendacao:** use `threading`. Documente GIL como limitacao real. Bonus no slide.

## Prazo

Sugestao:
- Dia 1-2: esqueleto + row-strip funcionando
- Dia 3: testes vs sequencial + benchmark
- Dia 4-5: analise + slides desta frente
- Dia 6: melhoria (se der tempo)
- Dia 7: integrar + ensaiar apresentação

## Duvidas

Pergunta no grupo. Leader (quem criou repo) é o integrador final.