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
    # Todo vértice acrescentado precisa ser adjacente aos selecionados.
    livres_compativeis = sum(
        all(matriz[vertice][outro] for outro in selecionados)
        for vertice, decisao in enumerate(solucao_parcial)
        if decisao is None
    )
    limite_superior = len(selecionados) + livres_compativeis
    return limite_superior > tamanho_melhor


def resolver_clique_maxima(matriz, estatisticas=None):
    """Resolve Clique Máxima; preenche contadores somente quando solicitado."""
    melhor = solucao_gulosa(matriz)
    solucao_parcial = [None] * len(matriz)

    if estatisticas is not None:
        estatisticas.clear()
        estatisticas.update({
            "nos_visitados": 0,
            "ramos_testados": 0,
            "podas_inconsistencia": 0,
            "podas_limite_superior": 0,
            "folhas_completas": 0,
            "melhorias": 0,
            "melhor_gulosa": len(melhor),
            "melhor_final": 0,
        })

    def busca_branch_and_bound(indice):
        nonlocal melhor
        if estatisticas is not None:
            estatisticas["nos_visitados"] += 1
        if eh_completa(solucao_parcial, indice):
            if estatisticas is not None:
                estatisticas["folhas_completas"] += 1
            selecionados = vertices_selecionados(solucao_parcial)
            if len(selecionados) > len(melhor):
                melhor = selecionados
                if estatisticas is not None:
                    estatisticas["melhorias"] += 1
            return

        for decisao in (1, 0):
            solucao_parcial[indice] = decisao
            if estatisticas is not None:
                estatisticas["ramos_testados"] += 1
            if not eh_consistente(matriz, solucao_parcial):
                if estatisticas is not None:
                    estatisticas["podas_inconsistencia"] += 1
            elif not eh_promissora(matriz, solucao_parcial, len(melhor)):
                if estatisticas is not None:
                    estatisticas["podas_limite_superior"] += 1
            else:
                busca_branch_and_bound(indice + 1)
            # Retrocesso: libera a decisão para o próximo ramo.
            solucao_parcial[indice] = None

    busca_branch_and_bound(0)
    if estatisticas is not None:
        estatisticas["melhor_final"] = len(melhor)
    return melhor
