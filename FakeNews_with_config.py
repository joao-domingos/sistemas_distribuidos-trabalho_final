"""
Simulacao sequencial de Propagacao de Fake News.

Copia de FakeNews.py com 2 mudancas minimas:
- importa constantes de config.py (cenario padronizado)
- mantem toda logica, prints e estrutura originais intactos

Use para demonstracao visual do comportamento sequencial.
Para benchmark/medicao, use sequencial.py (retorna dados estruturados).
"""

import random
import time
from copy import deepcopy

import config
# o deepcopy garante independencia, as alteracoes em objetos
# aninhados nao afetam o original

IGNORANTE = 0
ESPALHADOR = 1
INATIVO = 2


def criar_grade(linhas, colunas, percentual_espalhadores=0.02, semente=42):
    """
    Cria uma matriz inicial.
    A maior parte da populacao comeca ignorante.
    Uma pequena parte comeca como espalhadora da fake news.
    """
    random.seed(semente)

    grade = [[IGNORANTE for _ in range(colunas)] for _ in range(linhas)]

    total_celulas = linhas * colunas
    total_espalhadores = int(total_celulas * percentual_espalhadores)

    for _ in range(total_espalhadores):
        i = random.randint(0, linhas - 1)
        j = random.randint(0, colunas - 1)
        grade[i][j] = ESPALHADOR

    return grade


def contar_vizinhos_espalhadores(grade, i, j):
    """
    Conta quantos vizinhos ao redor da celula estao espalhando a fake news.
    Usa vizinhanca de Moore: ate 8 vizinhos.
    """
    linhas = len(grade)
    colunas = len(grade[0])

    total = 0

    for di in [-1, 0, 1]:
        for dj in [-1, 0, 1]:
            if di == 0 and dj == 0:
                continue

            ni = i + di
            nj = j + dj

            if 0 <= ni < linhas and 0 <= nj < colunas:
                if grade[ni][nj] == ESPALHADOR:
                    total += 1

    return total


def proxima_geracao(grade, limiar_convencimento=2):
    """
    Calcula a proxima geracao da simulacao.

    Regra simplificada:
    - Ignorante vira espalhador se tiver pelo menos 'limiar_convencimento'
      vizinhos espalhadores.
    - Espalhador vira inativo na proxima geracao.
    - Inativo permanece inativo.
    """
    linhas = len(grade)
    colunas = len(grade[0])

    nova_grade = deepcopy(grade)

    for i in range(linhas):
        for j in range(colunas):

            if grade[i][j] == IGNORANTE:
                vizinhos = contar_vizinhos_espalhadores(grade, i, j)

                if vizinhos >= limiar_convencimento:
                    nova_grade[i][j] = ESPALHADOR

            elif grade[i][j] == ESPALHADOR:
                nova_grade[i][j] = INATIVO

            elif grade[i][j] == INATIVO:
                nova_grade[i][j] = INATIVO

    return nova_grade


def contar_estados(grade):
    """Conta quantas celulas existem em cada estado."""
    contagem = {
        IGNORANTE: 0,
        ESPALHADOR: 0,
        INATIVO: 0
    }

    for linha in grade:
        for celula in linha:
            contagem[celula] += 1

    return contagem


def imprimir_grade(grade, limite=30):
    """Mostra parte da grade no terminal."""
    simbolos = {
        IGNORANTE: ".",
        ESPALHADOR: "E",
        INATIVO: "N"
    }

    linhas = min(len(grade), limite)
    colunas = min(len(grade[0]), limite)

    for i in range(linhas):
        linha = ""
        for j in range(colunas):
            linha += simbolos[grade[i][j]] + " "
        print(linha)
    print()


def executar_simulacao(
    linhas=None,
    colunas=None,
    geracoes=None,
    percentual_espalhadores=None,
    limiar_convencimento=None,
    semente=None,
    mostrar_grade=False
):
    """Executa a simulacao sequencial completa. Params de config.py se None."""

    # usa config.py como default — cenario padronizado entre versoes
    linhas = linhas if linhas is not None else config.LINHAS
    colunas = colunas if colunas is not None else config.COLUNAS
    geracoes = geracoes if geracoes is not None else config.GERACOES
    percentual_espalhadores = (
        percentual_espalhadores
        if percentual_espalhadores is not None
        else config.PERCENTUAL_ESPALHADORES
    )
    limiar_convencimento = (
        limiar_convencimento
        if limiar_convencimento is not None
        else config.LIMIAR_CONVENCIMENTO
    )
    semente = semente if semente is not None else config.SEMENTE

    grade = criar_grade(
        linhas,
        colunas,
        percentual_espalhadores,
        semente
    )

    print("=== SIMULACAO SEQUENCIAL DE PROPAGACAO DE FAKE NEWS ===")
    print(f"Tamanho da grade: {linhas} x {colunas} ({linhas*colunas:,} pessoas)")
    print(f"Geracoes: {geracoes}")
    contagem_inicial = contar_estados(grade)
    print(
        f"Percentual inicial de espalhadores: "
        f"{percentual_espalhadores * 100:.2f}% "
        f"({contagem_inicial[ESPALHADOR]:,} espalhadores reais)"
    )
    print(f"Limiar de convencimento: {limiar_convencimento} vizinhos")
    print()

    inicio = time.time()

    for geracao in range(geracoes):
        grade = proxima_geracao(grade, limiar_convencimento)

        contagem = contar_estados(grade)

        print(
            f"Geracao {geracao + 1:03d} | "
            f"Ignorantes: {contagem[IGNORANTE]:>10,} | "
            f"Espalhadores: {contagem[ESPALHADOR]:>10,} | "
            f"Inativos: {contagem[INATIVO]:>10,}"
        )

        if mostrar_grade:
            imprimir_grade(grade)

        if contagem[ESPALHADOR] == 0:
            print("\nA propagacao terminou: nao ha mais espalhadores.")
            break

    fim = time.time()

    tempo_total = fim - inicio

    print()
    print("=== RESULTADO FINAL ===")
    print(f"Tempo total de execucao: {tempo_total:.4f} segundos")

    contagem_final = contar_estados(grade)
    total = linhas * colunas

    print(f"Ignorantes finais: {contagem_final[IGNORANTE]:,} ({contagem_final[IGNORANTE] / total * 100:,.2f}%)")
    print(f"Espalhadores finais: {contagem_final[ESPALHADOR]:,} ({contagem_final[ESPALHADOR] / total * 100:,.2f}%)")
    print(f"Inativos finais: {contagem_final[INATIVO]:,} ({contagem_final[INATIVO] / total * 100:,.2f}%)")


if __name__ == "__main__":
    # cenario padronizado via config.py
    executar_simulacao(
        linhas=config.LINHAS,
        colunas=config.COLUNAS,
        geracoes=config.GERACOES,
        percentual_espalhadores=config.PERCENTUAL_ESPALHADORES,
        limiar_convencimento=config.LIMIAR_CONVENCIMENTO,
        semente=config.SEMENTE,
        mostrar_grade=False
    )