from itertools import combinations


def vertices_selecionados(solucao_parcial):
    return [vertice for vertice, decisao in enumerate(solucao_parcial) if decisao == 1]


def solucao_gulosa(matriz):
    clique = []
    for vertice, linha in enumerate(matriz):
        if all(linha[outro] for outro in clique):
            clique.append(vertice)
    return clique


def eh_completa(solucao_parcial, indice):
    return indice == len(solucao_parcial)


def eh_consistente(matriz, solucao_parcial):
    selecionados = vertices_selecionados(solucao_parcial)
    return all(matriz[vertice][outro] for vertice, outro in combinations(selecionados, 2))


def eh_promissora(matriz, solucao_parcial, tamanho_melhor):
    selecionados = vertices_selecionados(solucao_parcial)
    # Qualquer extensão só pode usar vértices livres vizinhos de toda a clique parcial.
    livres_compativeis = sum(
        all(matriz[vertice][outro] for outro in selecionados)
        for vertice, decisao in enumerate(solucao_parcial)
        if decisao is None
    )
    limite_superior = len(selecionados) + livres_compativeis
    return limite_superior > tamanho_melhor


def resolver_clique_maxima(matriz):
    melhor = solucao_gulosa(matriz)
    solucao_parcial = [None] * len(matriz)

    def busca_branch_and_bound(indice):
        nonlocal melhor
        if eh_completa(solucao_parcial, indice):
            selecionados = vertices_selecionados(solucao_parcial)
            if len(selecionados) > len(melhor):
                melhor = selecionados
            return

        for decisao in (1, 0):
            solucao_parcial[indice] = decisao
            if eh_consistente(matriz, solucao_parcial) and eh_promissora(
                matriz, solucao_parcial, len(melhor)
            ):
                busca_branch_and_bound(indice + 1)
            # Deixa o vértice livre para a próxima ramificação.
            solucao_parcial[indice] = None

    busca_branch_and_bound(0)
    return melhor
