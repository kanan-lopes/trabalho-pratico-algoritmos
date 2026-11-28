#!/usr/bin/env python3
from entrada_saida import executar, exibir_atribuicao, ler_formula
from reducoes import resolver_tres_sat


def resolver_instancia(caminho):
    quantidade_variaveis, clausulas = ler_formula(caminho, maximo_literais=3)
    return resolver_tres_sat(quantidade_variaveis, clausulas)


if __name__ == "__main__":
    raise SystemExit(executar(resolver_instancia, exibir_atribuicao))
