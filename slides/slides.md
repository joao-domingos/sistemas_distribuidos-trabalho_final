---
title: "Propagação de Fake News em Sistemas Paralelos e Distribuídos"
subtitle: "Trabalho Prático — Autômato Celular 2D"
author:
  - "Aluno 1 — [NOME] (RA: [RA])"
  - "Aluno 2 — [NOME] (RA: [RA])"
  - "Aluno 3 — [NOME] (RA: [RA])"
  - "Aluno 4 — [NOME] (RA: [RA])"
institute: "[INSTITUIÇÃO] — [CAMPUS/CURSO]"
date: "[DATA DA APRESENTAÇÃO]"
lang: pt-BR
theme: Madrid
colortheme: default
fonttheme: professionalfonts
aspectratio: 169
header-includes: |
  \subject{Sistemas Distribuídos}
  \keywords{Fake News, Autômato Celular, Threads, Sockets}
  \usepackage{tikz}
  \usetikzlibrary{arrows.meta, positioning}
  \beamertemplatenavigationsymbolsempty
  \setbeamertemplate{footline}{
    \leavevmode
    \hbox{
      \begin{beamercolorbox}[wd=.5\paperwidth,ht=2.5ex,dp=1ex,leftskip=.3cm]{author in head/foot}
        \usebeamerfont{author in head/foot}Grupo -- Sistemas Distribuídos
      \end{beamercolorbox}
      \begin{beamercolorbox}[wd=.5\paperwidth,ht=2.5ex,dp=1ex,rightskip=.3cm]{title in head/foot}
        \usebeamerfont{title in head/foot}\insertshorttitle\hfill\insertframenumber/\inserttotalframenumber
      \end{beamercolorbox}
    }
  }
---

# Capa

::: columns
:::: {.column width="55%"}

**Propagação de Fake News
em Sistemas Paralelos e Distribuídos**

Trabalho Prático — Autômato Celular 2D

**Disciplina:** [NOME DA DISCIPLINA]
**Professor(a):** [NOME]
**Instituição:** [INSTITUIÇÃO]

::::
:::: {.column width="45%"}

**Integrantes:**

- [Aluno 1 — NOME (RA)]
- [Aluno 2 — NOME (RA)]
- [Aluno 3 — NOME (RA)]
- [Aluno 4 — NOME (RA)]

**Data:** [DD/MM/AAAA]

::::
:::

# Sumário

1. Descrição do problema
2. Modelo computacional (autômato celular 2D)
3. Vizinhança de Moore e regra de transição
4. Solução sequencial
5. Versão paralela (threads)
6. Versão distribuída (sockets)
7. Divisão de matriz / processamento
8. Configuração experimental
9. Divisão de matriz / processamento
10. Configuração experimental
11. Resultados — speedup e eficiência
12. Análise de gargalos (paralela)
13. Gargalos e comunicação (distribuída)
14. Dificuldades encontradas
15. Melhorias e extensões
16. Conclusão
17. Referências bibliográficas
18. Contribuição individual dos integrantes

# 1. Descrição do Problema

## O que é fake news e por que simular?

- Fake news se espalham em rede, não aleatoriamente
- Necessidade de entender **dinâmica de propagação**
- Modelo simples $\rightarrow$ generalização para fenômenos reais

## O problema

- Simular a propagação de uma informação em uma **população**
- População = **matriz 2D** (cada célula = um indivíduo)
- Indivíduo evolui em **gerações discretas**
- Objetivo: comparar implementações sequencial, paralela e distribuída

# 2. Modelo Computacional

## Conceitos fundamentais

- **Autômato Celular** -- modelo discreto no espaço (matriz) e no tempo (gerações)
- **Grade 2D** -- a população é uma matriz `L × C`; cada posição = 1 indivíduo
- **Geração** -- iteração discreta: olha o estado atual, calcula o próximo, substitui a grade
- **Sincronia** -- vizinhos lidos sempre da **geração anterior** (evita dependências circulares)
- **Borda** -- células nas extremidades têm menos vizinhos; fora da grade = ignorado

## Os 3 estados (`base/grade.py`)

- `0` -- **Ignorante** (nunca recebeu a informação)
- `1` -- **Espalhador** (recebeu e está compartilhando)
- `2` -- **Inativo** (já compartilhou, parou)

**Ignorante** -- ponto de partida, maioria da população; pode "acordar" se convencido.

**Espalhador** -- vetor da propagação; vira Inativo na próxima geração.

**Inativo** -- estado terminal; não muda mais.

# 3. Vizinhança e Regra

## Vizinhança de Moore (8 vizinhos)

- Cada célula observa os **8 vizinhos ao redor** (4 cardeais + 4 diagonais)
- Estrutura de **stencil** padrão em simulações em grade

```{=latex}
\begin{center}
\begin{tikzpicture}[scale=1.0, every node/.style={font=\small}]
  % central cell X
  \draw[fill=blue!25, very thick] (0,0) rectangle (1,1) node[midway] {\textbf{X}};

  % 8 neighbors
  \foreach \x/\y/\name in {%
    -1/1/A, 0/1/B, 1/1/C,
    -1/0/D,                1/0/E,
    -1/-1/F, 0/-1/G, 1/-1/H}
  {
    \draw[fill=orange!20] (\x,\y) rectangle (\x+1,\y+1) node[midway] {\name};
  }

  % arrows from X to each neighbor
  \foreach \dx/\dy in {-1/1, 0/1, 1/1, -1/0, 1/0, -1/-1, 0/-1, 1/-1}
  {
    \draw[->, thick, red!70!black] (0.5,0.5) -- (\dx+0.5, \dy+0.5);
  }

  % caption
  \node[below=0.4cm, font=\small\itshape] at (0.5, -1.7)
    {X observa todos os 8 vizinhos: $\{A, B, C, D, E, F, G, H\}$};
\end{tikzpicture}
\end{center}
```

- Bordas: vizinhos fora da grade são ignorados
- **Moore vs von Neumann**: Moore tem 8 (inclui diagonais); von Neumann tem só 4 (cardeais)

## Regra de transição

- **Ignorante** $\rightarrow$ Espalhador se **>= `limiar_convencimento`** vizinhos são Espalhadores
- **Espalhador** $\rightarrow$ Inativo (sempre, na próxima geração)
- **Inativo** $\rightarrow$ Inativo (não muda)

Gerações são **síncronas**: aplica-se a regra a uma **cópia** da grade, evitando que mudanças no meio do loop afetem o resto.

# 4. Solução Sequencial

## Estrutura do código (`sequencial.py`)

- Importa lógica pura de `base/`
- Loop principal: `for _ in range(geracoes)`
- Mede `time.perf_counter()` por geração
- Para quando `espalhador == 0`

## Saída do `executar()`

```python
{
    "tempos_por_geracao": [...],
    "contagens": [
        {"ignorante": .., "espalhador": .., "inativo": ..},
        ...
    ],
    "tempo_total": float,
    "geracoes_rodadas": int,
    "metadata": {"versao": "sequencial"},
}
```

- **Baseline** para validar versões paralela e distribuída
- Com mesma `semente` $\rightarrow$ `contagens` finais idênticas em todas as versões

# 5. Versão Paralela (Threads)

## Decisões de design

- `threading.Thread` (não `multiprocessing` — exigência do enunciado)
- **Row-strip**: cada thread cuida de um intervalo `[i_start, i_end)` de linhas
- Threads leem da grade inteira, escrevem **apenas na sua fatia**
- Sem `Lock` — escritas disjuntas $\rightarrow$ zero race condition
- Cópia rasa por geração: `[linha[:] for linha in grade]`

## Esqueleto do worker

```python
def _worker(grade, nova_grade, i_start, i_end, limiar, colunas):
    for i in range(i_start, i_end):
        for j in range(colunas):
            # mesma regra de Moore; escreve em nova_grade[i][j]
            ...
```

## Validação lógica

- Mesma `semente` + mesmos parâmetros $\rightarrow$ mesmas `contagens` que `sequencial.py`
- Bug típico: off-by-one em `i_end` ou faixa não-inteira
- **GIL é esperado**: speedup ~ 1.0 ou pior — documentar como limitação

# 6. Versão Distribuída (Sockets)

## Decisões de design

- TCP sockets, payloads `pickle` com prefixo de tamanho `!I` (4 bytes big-endian)
- **Coordinator** (`distribuido/servidor.py`) implementa `interface.executar`
- **Worker** (`distribuido/cliente.py`) roda em processo separado via `subprocess.Popen`
- Coordenador divide a grade em **slabs** (fatias horizontais) com `halo.py`
- Módulos auxiliares: `halo.py` (split/merge), `protocolo.py` (framing), `load_balancer.py` (autoscaling), `config_dist.py` (defaults)

# 7. Protocolo de Comunicação

## Protocolo de comunicação

```
+----------+--------------------------+
| 4 bytes  |   payload (pickle)       |
| tamanho  |   {tipo, slab, halo, ...}|
+----------+--------------------------+
```

- **`struct.pack("!I", len)`** -- cabeçalho big-endian de 4 bytes com o tamanho do payload
- **`pickle.dumps(obj)`** -- serialização (suporta listas aninhadas de int)
- Mensagens: `{"tipo": "geracao", slab, halo, limiar, ...}` e `{"tipo": "resultado", nova_slab, tempo_compute, ...}`
- `{"tipo": "fim"}` encerra o worker

# 8. Halo Exchange

## Halo exchange

```{=latex}
\begin{center}
\begin{tikzpicture}[scale=0.85, every node/.style={font=\small}]
  % halo top
  \draw[fill=gray!30, dashed] (0,5) rectangle (6,6) node[midway, font=\small\itshape] {halo top (linha 0)};
  \draw[fill=orange!20] (0,4) rectangle (3,5) node[midway] {Worker 1};
  \draw[fill=orange!20] (3,4) rectangle (6,5) node[midway] {Worker 2};
  % halo entre
  \draw[fill=gray!30, dashed] (0,3) rectangle (6,4) node[midway, font=\small\itshape] {halo entre (workers 1 e 2)};
  \draw[fill=orange!20] (0,2) rectangle (3,3) node[midway] {Worker 1};
  \draw[fill=orange!20] (3,2) rectangle (6,3) node[midway] {Worker 2};
  % halo bot
  \draw[fill=gray!30, dashed] (0,1) rectangle (6,2) node[midway, font=\small\itshape] {halo bot};
  \draw[fill=orange!20] (0,0) rectangle (3,1) node[midway] {Worker 1};
  \draw[fill=orange!20] (3,0) rectangle (6,1) node[midway] {Worker 2};
\end{tikzpicture}
\end{center}
```

- Cada worker recebe **1 linha acima + 1 linha abaixo** da sua slab (exceto nas bordas)
- Halo é **contexto** para Moore -- não é parte do resultado devolvido
- `extrair_halo(grade, i_start, i_end, linhas_total)` retorna `{"top": linha | None, "bot": linha | None}`

## Validação lógica

- Mesma `semente` $\rightarrow$ mesmas `contagens` finais (validado contra `sequencial.py`)
- Bug típico: halo off-by-one nas bordas superior/inferior
- Função `juntar_slabs()` reconstrói grade completa a partir dos retornos

# 9. Divisão de Matriz / Processamento

## Paralelo

- Divisão por **linhas** (row-strip)
- Faixas contíguas: `[0, L/T)`, `[L/T, 2L/T)`, ...
- Se `linhas % num_threads != 0`: distribuir resto nas primeiras faixas

## Distribuído

- Mesmo esquema de row-strip via `dividir_grade(linhas, num_workers)`
- Cada worker recebe `linhas / num_workers` linhas + 2 linhas de halo
- Comunicação **síncrona** por geração (coordenador aguarda todos antes de avançar)
- Load balancer pode **mudar o número de workers em runtime** (re-Slab a cada evento)

# 10. Configuração Experimental

## Ambiente

- **Processador:** [MODELO]
- **Núcleos:** [N]
- **RAM:** [GB]
- **SO:** [DISTRO / VERSÃO]
- **Python:** [VERSÃO]
- **Interpretador:** [CPython / PyPy / etc]

## Cenários varridos (`config.py`)

- Tamanhos: `[(100,100), (316,316), (500,500)]`
- Gerações: `[20, 50]`
- Threads: `[1, 2, 4, 8]`
- Workers: `[1, 2, 4]`
- Repetições por cenário: `3`
- Semente fixa: `42`

# 11. Resultados — Speedup e Eficiência

## Speedup

- `S(p) = T_sequencial / T_paralelo(p)`
- Ideal: `S(p) = p` (linear)
- Real: limitado por **GIL** (paralelo) e **custo de comunicação** (distribuído)

## Eficiência

- `E(p) = S(p) / p`
- Ideal: `E(p) = 1.0`
- Real: cai com o aumento de `p` por overhead de sincronização

## Tabela comparativa

| Cenário | T_seq (s) | T_par (s) | T_dist (s) | S_par | S_dist | E_par | E_dist |
|---|---|---|---|---|---|---|---|
| 100x100,  1T/1W | ... | ... | ... | 1.00 | 1.00 | 1.00 | 1.00 |
| 100x100,  2T/2W | ... | ... | ... | ... | ... | ... | ... |
| 100x100,  4T/4W | ... | ... | ... | ... | ... | ... | ... |
| 316x316,  1T/1W | ... | ... | ... | ... | ... | ... | ... |
| 316x316,  2T/2W | ... | ... | ... | ... | ... | ... | ... |
| 316x316,  4T/4W | ... | ... | ... | ... | ... | ... | ... |
| 500x500,  1T/1W | ... | ... | ... | ... | ... | ... | ... |
| 500x500,  2T/2W | ... | ... | ... | ... | ... | ... | ... |
| 500x500,  4T/4W | ... | ... | ... | ... | ... | ... | ... |

## Gráficos

- Tempo total $\times$ número de threads/workers
- Speedup $\times$ número de threads/workers
- Eficiência $\times$ número de threads/workers
- (Imagens geradas a partir de `resultados/benchmark.csv`)

# 12. Análise de Gargalos

## Gargalos — versão paralela

- **GIL** do CPython impede paralelismo real de CPU
- Overhead de criação/sincronização de threads
- Contenção de cache em acessos à grade compartilhada

# 13. Gargalos e Comunicação (Distribuído)

## Gargalos — versão distribuída

- **Serialização** (`pickle`) a cada geração
- **Latência TCP** (loopback ou LAN)
- **Sincronização** (coordinator aguarda todos os workers)
- Tamanho do halo (1 linha por vizinhança) cresce em slabs pequenos
- **Overhead do master**: aceita conexão, redistribui slabs, monitora tempos

## Análise de comunicação

- Bytes transferidos por geração: `O(L × C)` (soma dos slabs)
- Predominância: payload do slab $>$ overhead do header `!I`
- Master mede **tempo_comm** vs **tempo_compute** separadamente por geração

## Load balancer dinâmico (`load_balancer.py`)

- Observa tempos de compute por worker (janela deslizante)
- **Spawn**: detecta worker $>$ `1.5x` a média do cluster $\rightarrow$ divide slab do lento
- **Kill**: cluster ocioso (rápido $<$ `0.4x` média) $\rightarrow$ mata o mais rápido
- Bounds: `min_workers` $\leq$ N $\leq$ `max_workers`
- Redistribui slabs a cada decisão (sem interromper a simulação)

## Métricas medidas

| Métrica | O que mostra |
|---|---|
| `tempo_comm_total` | Tempo total em rede + serialização (master $\leftrightarrow$ workers) |
| `tempo_compute_total` | Tempo total de processamento real nas slabs |
| `num_workers_inicial` $\rightarrow$ `num_workers_final` | Efeito do load balancer |
| `eventos_lb` | Lista de `spawn`/`kill` por geração |

# 14. Dificuldades Encontradas

## Implementação

- Garantir equivalência lógica (mesma `semente` $\rightarrow$ mesma `contagens`)
- Sincronização de halo sem condições de corrida
- Detecção de off-by-one em faixas de linhas (slabs inclusivo-inclusivo)
- GIL e o impacto medido no speedup da versão paralela
- **Load balancer**: definir limiares (`1.5x`, `0.4x`) sem causar thrashing
- **Framing TCP**: `pickle` + `struct.pack("!I", len)` -- `recv()` pode retornar parcial, precisa de loop

## Experimentação

- Variações de tempo muito pequenas em grades pequenas $\rightarrow$ ruído de medição
- Necessidade de múltiplas repetições (`NUM_REPETICOES=3`) para média
- Espaço de cenários explode com cross-product (tamanho × threads × reps)
- Workers remotos em **Docker** introduziram variabilidade extra (cold start, network bridge)

## Docker & deploy

- 1 imagem (`Dockerfile`) com 2 papéis via `ROLE=master` / `ROLE=worker` no `entrypoint.py`
- `docker-compose.yml` escala workers com `--scale worker=N` (DNS interno resolve `master`)
- Containers adicionam overhead de network bridge, mas demonstram **infra como código**
- Multi-host real: mesma imagem, só ajustar `MASTER_HOST` para IP da outra máquina

# 15. Melhorias e Extensões

## Implementadas

- **Load balancer dinâmico** -- `load_balancer.py` spawn/kill em runtime baseado em desbalanceamento
- **Deploy com Docker Compose** -- `distribuido/docker/` com master + N workers escaláveis
- **Métricas separadas** -- `tempo_comm` vs `tempo_compute` por geração (para análise de gargalos)
- **CLI flags no master** -- `--workers N`, `--host`, `--porta`, `--lb` (load balance on/off)
- **Módulos separados** -- `halo.py` (split/merge), `protocolo.py` (framing), `config_dist.py` (defaults)

## Justificativa técnica

- **Load balancer**: workers heterogêneos (containers em hosts diferentes) podem ficar desbalanceados; reagir automaticamente evita intervenção manual. Janela deslizante (N=3) evita reagir a ruído de uma única geração.
- **Docker**: enunciado pede "múltiplos processos/máquinas" -- containers fornecem isolamento real (PID/net namespaces) sem precisar de 2 máquinas físicas, e o mesmo `docker-compose.yml` escala para verdadeiro multi-host.
- **Métricas separadas**: separar comunicação e compute permite identificar se um gargalo é de rede ou CPU -- crucial para decidir se vale otimizar halo (rede) ou paralelizar mais (CPU).
- **Módulos**: cada arquivo < 200 linhas, testável independentemente, segue o mesmo padrão de `base/` (funções puras no `halo.py`, lógica no `servidor.py`/`cliente.py`).

# 16. Conclusão

- Modelo simples de autômato celular captura bem a dinâmica de propagação
- Versão paralela em Python é limitada pelo GIL — **speedup ~ 1.0** (esperado)
- Versão distribuída **escalaria** com mais hosts, mas em single-host o overhead domina
- Trabalho ilustra trade-offs reais entre **paralelismo** e **custo de sincronização/comunicação**

# 17. Referências Bibliográficas

- [SOBEL: papers sobre autômatos celulares e propagação de informação]
- [SOBEL: documentação de `threading` / `socket` / `multiprocessing` Python]
- [SOBEL: papers sobre MPI / halo exchange / paralelização de stencil]
- [SOBEL: livros-texto de sistemas distribuídos / paralelos]

# 18. Contribuição Individual dos Integrantes

| Integrante | Contribuição |
|---|---|
| [Aluno 1] | [SEÇÃO: código, slides, análise, refs] |
| [Aluno 2] | [SEÇÃO: código, slides, análise, refs] |
| [Aluno 3] | [SEÇÃO: código, slides, análise, refs] |
| [Aluno 4] | [SEÇÃO: código, slides, análise, refs] |

# Obrigado

- Perguntas?
