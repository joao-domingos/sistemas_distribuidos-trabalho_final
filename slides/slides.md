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
9. Resultados — speedup e eficiência
10. Análise de gargalos e comunicação
11. Dificuldades encontradas
12. Melhorias e extensões
13. Conclusão
14. Referências bibliográficas
15. Contribuição individual dos integrantes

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

- TCP sockets, payloads `pickle` com prefixo de tamanho `!I`
- **Coordinator** (`distribuido/servidor.py`) implementa `interface.executar`
- **Worker** (`distribuido/cliente.py`) roda em processo separado
- Coordenador divide a grade em **slabs** (fatias horizontais)

## Halo exchange

```
[--- halo top ---]
[--- worker 1 ---]
[--- halo entre ---]
[--- worker 2 ---]
[--- halo bot ---]
```

- Cada worker recebe a linha acima e abaixo da sua slab
- Halo é **contexto**, não é parte do resultado
- Worker devolve só a sua slab atualizada

## Validação lógica

- Mesma `semente` $\rightarrow$ mesmas `contagens` finais
- Bug típico: halo off-by-one nas bordas superior/inferior

# 7. Divisão de Matriz / Processamento

## Paralelo

- Divisão por **linhas** (row-strip)
- Faixas contíguas: `[0, L/T)`, `[L/T, 2L/T)`, ...
- Se `linhas % num_threads != 0`: distribuir resto nas primeiras faixas

## Distribuído

- Mesmo esquema de row-strip
- Cada worker recebe `linhas / num_workers` linhas + 2 linhas de halo
- Comunicação síncrona por geração (coordinator aguarda todos)

# 8. Configuração Experimental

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

# 9. Resultados — Speedup e Eficiência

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

# 10. Análise de Gargalos e Comunicação

## Gargalos — versão paralela

- **GIL** do CPython impede paralelismo real de CPU
- Overhead de criação/sincronização de threads
- Contenção de cache em acessos à grade compartilhada

## Gargalos — versão distribuída

- **Serialização** (`pickle`) a cada geração
- **Latência TCP** (loopback ou LAN)
- **Sincronização** (coordinator aguarda todos os workers)
- Tamanho do halo (1 linha por vizinhança) cresce em slabs pequenos

## Análise de comunicação (distribuído)

- Bytes transferidos por geração: `O(L × C × num_workers / num_workers) = O(L × C)`
- Predominância: payload do slab $>$ overhead do header `!I`
- Otimização possível: async halo / overlap compute-comm

# 11. Dificuldades Encontradas

## Implementação

- Garantir equivalência lógica (mesma `semente` $\rightarrow$ mesma `contagens`)
- Sincronização de halo sem condições de corrida
- Detecção de off-by-one em faixas de linhas
- GIL e o impacto medido no speedup

## Experimentação

- Variações de tempo muito pequenas em grades pequenas $\rightarrow$ ruído de medição
- Necessidade de múltiplas repetições (`NUM_REPETICOES=3`) para média
- Espaço de cenários explode com cross-product (tamanho × threads × reps)

# 12. Melhorias e Extensões

## Implementadas

- [LISTAR: probabilidades diferentes de convencimento / influenciadores / bots / múltiplas fake news / resistência / grafos / balanceamento dinâmico / visualização / estatísticas / otimizações / redução de comunicação / análise probabilística]

## Justificativa técnica

- [PARA CADA MELHORIA: por que, referências, impacto medido]

# 13. Conclusão

- Modelo simples de autômato celular captura bem a dinâmica de propagação
- Versão paralela em Python é limitada pelo GIL — **speedup ~ 1.0** (esperado)
- Versão distribuída **escalaria** com mais hosts, mas em single-host o overhead domina
- Trabalho ilustra trade-offs reais entre **paralelismo** e **custo de sincronização/comunicação**

# 14. Referências Bibliográficas

- [SOBEL: papers sobre autômatos celulares e propagação de informação]
- [SOBEL: documentação de `threading` / `socket` / `multiprocessing` Python]
- [SOBEL: papers sobre MPI / halo exchange / paralelização de stencil]
- [SOBEL: livros-texto de sistemas distribuídos / paralelos]

# 15. Contribuição Individual dos Integrantes

| Integrante | Contribuição |
|---|---|
| [Aluno 1] | [SEÇÃO: código, slides, análise, refs] |
| [Aluno 2] | [SEÇÃO: código, slides, análise, refs] |
| [Aluno 3] | [SEÇÃO: código, slides, análise, refs] |
| [Aluno 4] | [SEÇÃO: código, slides, análise, refs] |

# Obrigado

- Perguntas?
