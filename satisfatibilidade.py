#!/usr/bin/env python3
from entrada_saida import executar, exibir_atribuicao, ler_formula
from reducoes import resolver_satisfatibilidade


def resolver_instancia(caminho):
    quantidade_variaveis, clausulas = ler_formula(caminho)
    return resolver_satisfatibilidade(quantidade_variaveis, clausulas)


if __name__ == "__main__":
    raise SystemExit(executar(resolver_instancia, exibir_atribuicao))
