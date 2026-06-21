"""
Load balancer dinamico para o distrib.

Observa tempos de compute dos workers, detecta desbalanceamento, decide
quando adicionar ou remover workers em runtime. Simula autoscaling.
"""

from collections import deque
from typing import List, Optional, Tuple


class LoadBalancer:
    """
    Decide se o cluster deve crescer (spawn) ou diminuir (kill) baseado
    nos tempos recentes de cada worker.

    Conceito:
    - JANELA: quantas geracoes recentes considerar (evita reagir a ruido)
    - LIMIAR_DESBALANCO: quanto um worker pode ser mais lento que a media
      antes de considerarmos desbalanceado (ex: 1.5 = 50% mais lento)
    - MIN_WORKERS: nunca reduzir abaixo deste numero
    - MAX_WORKERS: nunca crescer acima deste numero
    """

    def __init__(
        self,
        min_workers: int = 2,
        max_workers: int = 8,
        janela: int = 3,
        limiar_desbalanco: float = 1.5,
    ):
        if min_workers < 1:
            raise ValueError("min_workers >= 1")
        if max_workers < min_workers:
            raise ValueError("max_workers >= min_workers")
        if janela < 1:
            raise ValueError("janela >= 1")

        self.min_workers = min_workers
        self.max_workers = max_workers
        self.janela = janela
        self.limiar_desbalanco = limiar_desbalanco

        # historico de tempos por worker
        # chave: id do worker (0, 1, 2, ...)
        # valor: deque com ultimas N medicoes de tempo de compute (em segundos)
        self.historico = {}

    def registrar_tempo(self, worker_id: int, tempo: float) -> None:
        """Registra tempo de compute de 1 worker nesta geracao."""
        if worker_id not in self.historico:
            self.historico[worker_id] = deque(maxlen=self.janela)
        self.historico[worker_id].append(tempo)

    def decidir_acao(self, num_workers_atual: int) -> Optional[Tuple[str, dict]]:
        """
        Decide se deve spawnar ou matar worker.

        Returns:
            None: cluster balanceado, nao faz nada
            ("spawn", {"worker_lento_id": int}): cria novo, divide slab do lento
            ("kill", {"worker_id": int}): remove worker (merge slab dele no vizinho)

        Algoritmo:
        1. Se ja temos poucos dados (< janela de medicoes), espera
        2. Calcula media de tempo por worker (ultimas N geracoes)
        3. Calcula media geral do cluster
        4. Se algum worker > media * limiar E ainda nao estamos no max:
           → spawn, divide slab do lento
        5. Se todos workers estao bem abaixo da media (ociosos) E nao estamos no min:
           → kill, merge no vizinho
        """
        # precisa de dados suficientes para todos workers
        for wid, tempos in self.historico.items():
            if len(tempos) < self.janela:
                return None

        # medias por worker
        medias = {
            wid: sum(tempos) / len(tempos)
            for wid, tempos in self.historico.items()
        }
        media_cluster = sum(medias.values()) / len(medias)

        # procura worker mais lento
        mais_lento_id = max(medias, key=medias.get)
        mais_lento_tempo = medias[mais_lento_id]

        # procura worker mais rapido
        mais_rapido_id = min(medias, key=medias.get)
        mais_rapido_tempo = medias[mais_rapido_id]

        # DECISAO 1: spawn se ha desbalanceamento significativo
        if (
            mais_lento_tempo > media_cluster * self.limiar_desbalanco
            and num_workers_atual < self.max_workers
        ):
            return ("spawn", {
                "worker_lento_id": mais_lento_id,
                "tempo_lento": mais_lento_tempo,
                "media_cluster": media_cluster,
            })

        # DECISAO 2: kill se todos estao muito rapidos (cluster ocioso)
        # criterio: mais rapido < media * 0.4 (60% mais rapido que media)
        # E temos mais que o minimo
        if (
            mais_rapido_tempo < media_cluster * 0.4
            and num_workers_atual > self.min_workers
        ):
            # mata o worker mais rapido (menos perda de trabalho)
            return ("kill", {
                "worker_id": mais_rapido_id,
                "tempo": mais_rapido_tempo,
                "media_cluster": media_cluster,
            })

        return None

    def limpar_historico_worker(self, worker_id: int) -> None:
        """Remove historico de worker que foi morto."""
        if worker_id in self.historico:
            del self.historico[worker_id]

    def adicionar_historico_worker(self, worker_id: int) -> None:
        """Inicializa historico para novo worker (sem dados ainda)."""
        if worker_id not in self.historico:
            self.historico[worker_id] = deque(maxlen=self.janela)