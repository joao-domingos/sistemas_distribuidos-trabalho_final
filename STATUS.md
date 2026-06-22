# STATUS — Estado do projeto

> Documento de retomada. Le isto primeiro se você (ou eu, numa nova sessao) voltar ao projeto.

## Resumo

Projeto de simulacao de propagacao de fake news via automato celular.
3 versoes: sequencial (baseline), paralelo (threading), distribuido (TCP sockets).
Core + 2 melhorias (Docker, Load Balancer) ja implementados.

## Branches

- `main` — branch principal, base compartilhada (sequencial + base + config + interface + benchmark)
- `distribuido` — branch ativa, com tudo do distribuido + melhorias

## O que esta PRONTO

### Core (branch main, mergeado em distribuido)
- `FakeNews.py` — original do professor, intacto
- `FakeNews_with_config.py` — demo visual com config.py
- `config.py` — constantes compartilhadas
- `interface.py` — contrato de `executar()`
- `base/` — logica pura (criar_grade, contar_estados, proxima_geracao, contar_vizinhos_espalhadores)
- `sequencial.py` — baseline funcional
- `benchmark.py` — framework que descobre versoes via import
- `README.md` — instrucoes gerais

### Distribuido (branch `distribuido`)
- `distribuido/__init__.py` — marca como modulo
- `distribuido/config_dist.py` — defaults locais
- `distribuido/protocolo.py` — send/recv TCP com framing
- `distribuido/halo.py` — split grade + halo + merge
- `distribuido/cliente.py` — worker standalone
- `distribuido/servidor.py` — master, implementa interface.executar
- `distribuido/load_balancer.py` — autoscaling dinamico
- `distribuido/docker/` — Dockerfile + compose + entrypoint + README
- `distribuido/README.md` — guia do par

### Validacao
- Sequencial vs Distribuido: mesma contagem final com mesma seed (94276/0/5580)
- Funciona com/sem load balancer

## O que esta PENDENTE

### Imediato (esta branch)
- [x] Adicionar flags LB no CLI (`--lb-min`, `--lb-max`, `--lb-janela`, `--lb-limiar`)
- [x] `resultados/plotar.py` — gera 3 graficos do CSV
- [x] Merge com branch `codex/paralela` do amigo (sem conflitos)
- [x] `benchmark.py` detecta as 3 versoes
- [x] Validacao logica: 3 versoes dao mesma contagem final (94276/0/5580)
- [x] Benchmark estendido (316x316 e 1000x1000) → `resultados/benchmark_grandes.csv`
- [x] Graficos estendidos → `resultados/grandes/*.png`
- [x] `distribuido/analise_distribuido.md` — template completo, preencher config experimental e refs

### Pendente
- [ ] Slides finais (voce esta editando `slides/slides.md`)
- [ ] Preencher config experimental em `analise_distribuido.md` secao 1
- [ ] Preencher referencias bibliograficas em `analise_distribuido.md` secao 11
- [ ] Atualizar `distribuido/README.md` com instrucoes do LB
- [ ] `analise_paralelo.md` (amigo faz, ou adaptar `paralelo/README.md`)

## Decisoes tomadas

- **Single-host multi-proc** para core (subprocess no mesmo PC)
- **TCP sockets + pickle** para comunicacao (simples, stdlib)
- **Row-strip partition** para dividir grade
- **Halo de 1 linha** acima/abaixo para vizinhanca Moore em bordas
- **Load balancer opcional** via flag `--lb`
- **Docker opcional** como bonus, demonstracao isolada

## Como retomar

```bash
git checkout distribuido
git status    # ver se ha mudancas nao commitadas
git log --oneline | head -10    # ver historico
cat STATUS.md    # ler este arquivo
```

## Comandos uteis

```bash
# rodar distrib core
python3 -m distribuido.servidor

# rodar distrib com LB
python3 -m distribuido.servidor --lb

# rodar benchmark (so sequencial + distrib por enquanto)
python3 benchmark.py --tudo

# ver CSV
cat resultados/benchmark.csv

# gerar graficos (apos plotar.py existir)
python3 resultados/plotar.py
```

## Cenario padrao (config.py)

- Grade: 316x316 (~100k pessoas)
- Geracoes: 50
- Espalhadores iniciais: 5%
- Limiar: 3 vizinhos
- Seed: 42
- Workers: 2
- Host: 127.0.0.1
- Porta: 50000

## Estrutura de arquivos

```
trabalho_final/
├── FakeNews.py                       # original
├── FakeNews_with_config.py           # demo
├── config.py                         # constantes
├── interface.py                      # contrato
├── base/                             # logica pura
│   ├── __init__.py
│   ├── grade.py
│   └── regra.py
├── sequencial.py                     # baseline
├── benchmark.py                      # runner
├── README.md                         # geral
├── paralelo/                         # branch do amigo
│   ├── README.md
│   ├── paralelo.py                   # <-- ele faz
│   └── analise_paralelo.md           # <-- ele faz
├── distribuido/                      # sua branch
│   ├── __init__.py
│   ├── config_dist.py
│   ├── protocolo.py
│   ├── halo.py
│   ├── cliente.py
│   ├── servidor.py
│   ├── load_balancer.py
│   ├── README.md
│   ├── analise_distribuido.md        # <-- falta
│   └── docker/
│       ├── Dockerfile
│       ├── docker-compose.yml
│       ├── entrypoint.py
│       └── README.md
├── slides/                           # <-- falta
└── resultados/                       # <-- falta
    ├── benchmark.csv
    └── plotar.py
```

## Contato / duvidas

- Professor: ver enunciado_atividade.txt
- Duvidas tecnicas: reabrir sessao com contexto deste arquivo