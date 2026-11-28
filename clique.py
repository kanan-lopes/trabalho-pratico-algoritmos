#!/usr/bin/env python3
from clique_maxima import resolver_clique_maxima
from entrada_saida import executar, exibir_vertices, ler_grafo


def resolver_instancia(caminho):
    return resolver_clique_maxima(ler_grafo(caminho))


if __name__ == "__main__":
    raise SystemExit(executar(resolver_instancia, exibir_vertices))
