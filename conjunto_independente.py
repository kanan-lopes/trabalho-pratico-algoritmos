#!/usr/bin/env python3
from clique_maxima import resolver_clique_maxima
from entrada_saida import executar, exibir_vertices, ler_grafo
from reducoes import grafo_complementar


def resolver_instancia(caminho):
    matriz = ler_grafo(caminho)
    return resolver_clique_maxima(grafo_complementar(matriz))


if __name__ == "__main__":
    raise SystemExit(executar(resolver_instancia, exibir_vertices))
