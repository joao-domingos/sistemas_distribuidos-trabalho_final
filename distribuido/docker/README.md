# Docker — Distrib cluster em containers

Sobe 1 master + N workers em containers isolados. Mesma arquitetura single-host, mas com isolamento de processo e network namespace.

## Pre-requisitos

- Docker 20+
- Docker Compose v2 (`docker compose`, sem hifens)

## Como usar

### Build da imagem

```bash
cd trabalho_final/distribuido/docker
docker compose build
```

### Rodar com 3 workers (default)

```bash
docker compose up
```

### Rodar com N workers

```bash
NUM_WORKERS=5 docker compose up --scale worker=5
```

### Rodar em background

```bash
NUM_WORKERS=3 docker compose up -d
docker compose logs -f master
```

### Parar

```bash
docker compose down
```

## O que acontece

1. `master` sobe, abre socket em `0.0.0.0:50000` dentro da rede `fakenews-net`
2. Workers sobem, leem env `MASTER_HOST=master` (nome do servico resolve via DNS interno do compose)
3. Cada worker conecta no master via TCP
4. Master distribui slabs, sincroniza halo, computa geracoes
5. Quando acaba, master manda `fim` pros workers, todos encerram

## Estrutura

```
distribuido/docker/
├── Dockerfile             # imagem Python com codigo
├── docker-compose.yml     # orqueestra master + N workers
├── entrypoint.py          # decide master vs worker por env ROLE
└── README.md              # este arquivo
```

## Configuracao via env vars

| Var | Default | Onde |
|---|---|---|
| `NUM_WORKERS` | 3 | compose escala workers |
| `ROLE` | master | entrypoint decide papel |
| `MASTER_HOST` | master | worker usa pra conectar |
| `MASTER_PORT` | 50000 | ambos |

## Por que Docker e nao "real multi-host"

- Mesmo PC, processos isolados (containers)
- Network bridge entre containers (DNS resolve `master` automaticamente)
- Nao precisa de 2 maquinas fisicas
- Demonstra: orquestracao, isolamento, declaracao de infra como codigo
- Pra migrar pra multi-host real: mesma imagem, so muda `MASTER_HOST` pro IP da outra maquina

## Troubleshooting

| Sintoma | Causa |
|---|---|
| `master` nao sobe | Porta 50000 ja em uso ou erro no Dockerfile |
| Workers nao conectam | `master` ainda nao aceitou conexoes, ou DNS nao resolveu `master` |
| `docker compose build` falha | Contexto errado. `context: ../..` aponta pra raiz do projeto |
| `NUM_WORKERS` ignorado | Variavel tem que ser setada antes do `docker compose up` |
| Container exit immediately | Ver `docker compose logs <service>` |

## Diferenca vs single-host (sem docker)

| Aspecto | Single-host | Docker |
|---|---|---|
| Isolamento | subprocess | container |
| Network | localhost | bridge network + DNS |
| Scaling | `--workers N` flag | `--scale worker=N` |
| Deploy | rodar python | build + up |
| Real "distrib" | nao (mesmo OS) | quase (namespaces separados) |
| Multi-host real | nao | so trocar MASTER_HOST |