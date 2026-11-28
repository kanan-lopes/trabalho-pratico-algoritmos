from clique_maxima import resolver_clique_maxima


def grafo_complementar(matriz):
    return [
        [0 if vertice == outro else 1 - aresta for outro, aresta in enumerate(linha)]
        for vertice, linha in enumerate(matriz)
    ]


def reduzir_sat_para_tres_sat(quantidade_variaveis, clausulas):
    quantidade_total = quantidade_variaveis
    clausulas_reduzidas = []
    for clausula in clausulas:
        if len(clausula) <= 3:
            clausulas_reduzidas.append(clausula)
            continue

        # Se os literais anteriores forem falsos, a variável auxiliar exige a continuação.
        anterior = clausula[0]
        for indice in range(1, len(clausula) - 2):
            quantidade_total += 1
            auxiliar = quantidade_total
            clausulas_reduzidas.append((anterior, clausula[indice], auxiliar))
            anterior = -auxiliar
        clausulas_reduzidas.append((anterior, clausula[-2], clausula[-1]))
    return quantidade_total, clausulas_reduzidas


def reduzir_tres_sat_para_clique(clausulas):
    ocorrencias = [
        (indice_clausula, literal)
        for indice_clausula, clausula in enumerate(clausulas)
        for literal in clausula
    ]
    matriz = [
        [
            int(clausula != outra_clausula and literal != -outro_literal)
            for outra_clausula, outro_literal in ocorrencias
        ]
        for clausula, literal in ocorrencias
    ]
    return matriz, ocorrencias


def formula_satisfeita(clausulas, atribuicao):
    return all(
        any(atribuicao[abs(literal) - 1] == (literal > 0) for literal in clausula)
        for clausula in clausulas
    )


def resolver_tres_sat(quantidade_variaveis, clausulas):
    matriz, ocorrencias = reduzir_tres_sat_para_clique(clausulas)
    clique = resolver_clique_maxima(matriz)
    if len(clique) != len(clausulas):
        return None

    # A clique escolhe um literal por cláusula. Variáveis livres começam como falsas.
    atribuicao = [False] * quantidade_variaveis
    for vertice in clique:
        _, literal = ocorrencias[vertice]
        atribuicao[abs(literal) - 1] = literal > 0

    if not formula_satisfeita(clausulas, atribuicao):
        raise RuntimeError("A atribuição recuperada falhou na validação da fórmula 3-SAT.")
    return atribuicao


def resolver_satisfatibilidade(quantidade_variaveis, clausulas):
    quantidade_total, clausulas_reduzidas = reduzir_sat_para_tres_sat(
        quantidade_variaveis, clausulas
    )
    atribuicao = resolver_tres_sat(quantidade_total, clausulas_reduzidas)
    if atribuicao is None:
        return None

    atribuicao_original = atribuicao[:quantidade_variaveis]
    if not formula_satisfeita(clausulas, atribuicao_original):
        raise RuntimeError("A atribuição recuperada falhou na validação da fórmula original.")
    return atribuicao_original
