# FakeNews — Sequencial / Paralelo / Distribuido

Simulacao de propagacao de fake news via autômato celular. Vizinhaca de Moore (8 vizinhos), 3 estados (ignorante/espalhador/inativo).

## Estrutura

```
.
├── FakeNews.py          # original fornecido pelo professor (intocado)
├── config.py            # constantes compartilhadas (tamanho grade, threads, etc)
├── interface.py         # contrato entre versoes (fn signature + return shape)
├── base/                # logica pura, sem I/O, sem paralelismo
│   ├── grade.py         # criar_grade, contar_estados
│   └── regra.py         # contar_vizinhos_espalhadores, proxima_geracao
├── sequencial.py        # baseline (1 thread)
├── paralelo.py          # a fazer (n threads, row-strip)
├── distribuido/         # a fazer (sockets/RMI)
│   ├── servidor.py
│   └── cliente.py
├── benchmark.py         # runner + CSV output
└── README.md
```

## Como rodar

### Sequencial
```bash
python sequencial.py
```

### Benchmark (sequencial agora, paralelo/distribuido quando existirem)
```bash
python benchmark.py                       # so sequencial
python benchmark.py --tudo                # detecta versoes disponiveis
python benchmark.py --versoes sequencial paralelo
```

## Como funciona `base/`

`base/` é o coração da simulação. Funções puras, sem efeito colateral.

| Função | O que faz | Quem usa |
|---|---|---|
| `criar_grade(linhas, colunas, %, semente)` | matriz inicial aleatoria | todas as versões |
| `contar_estados(grade)` | dict `{ignorante, espalhador, inativo}` | todas as versões |
| `contar_vizinhos_espalhadores(grade, i, j)` | conta vizinhos Moore | `proxima_geracao` |
| `proxima_geracao(grade, limiar)` | nova grade deepcopy | todas as versões |

### Para implementar uma nova versão

```python
# paralelo.py
from base import criar_grade, contar_estados, proxima_geracao
from interface import validar_parametros

def executar(linhas, colunas, geracoes, percentual_espalhadores,
             limiar_convencimento, semente, **kwargs):
    validar_parametros(linhas, colunas, geracoes, percentual_espalhadores, limiar_convencimento)

    num_threads = kwargs.get("num_threads", 4)

    grade = criar_grade(linhas, colunas, percentual_espalhadores, semente)
    tempos = []
    contagens = []

    for _ in range(geracoes):
        # aqui vai a logica paralela (threads, row-strip, etc)
        grade = proxima_geracao(grade, limiar_convencimento)
        tempos.append(...)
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

### Por que `base/` funciona pra todos

- `proxima_geracao` é pura: mesma entrada → mesma saída. Garantia de equivalência lógica entre versões.
- Versões paralelas/distribuidas podem chamar `proxima_geracao` em chunks, ou reimplementar a regra no chunk — desde que o resultado seja igual.
- `criar_grade` e `contar_estados` são stateless, thread-safe.

## Contrato (`interface.py`)

Toda versão implementa `executar(...)` com mesma assinatura e retorna dict no formato:

```python
{
    "tempos_por_geracao": [float, ...],
    "contagens": [{"ignorante": int, "espalhador": int, "inativo": int}, ...],
    "tempo_total": float,
    "geracoes_rodadas": int,
    "metadata": dict,
}
```

Benchmark não sabe se é sequencial, thread ou socket — só chama `executar` e coleta.

## Configuração experimental (preencher antes da apresentação)

- Processador:
- Núcleos:
- RAM:
- SO:
- Python:
- Cenários rodados: