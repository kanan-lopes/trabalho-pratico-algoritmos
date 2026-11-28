import unittest
from itertools import combinations, product
from pathlib import Path

from clique_maxima import eh_consistente, eh_promissora, resolver_clique_maxima, solucao_gulosa
from entrada_saida import ler_grafo
from reducoes import (
    formula_satisfeita,
    grafo_complementar,
    reduzir_sat_para_tres_sat,
    reduzir_tres_sat_para_clique,
    resolver_satisfatibilidade,
    resolver_tres_sat,
)


def tamanho_clique_por_forca_bruta(matriz):
    for tamanho in range(len(matriz), -1, -1):
        for vertices in combinations(range(len(matriz)), tamanho):
            if all(matriz[vertice][outro] for vertice, outro in combinations(vertices, 2)):
                return tamanho


class TesteClique(unittest.TestCase):
    def teste_consistencia_verifica_todos_os_vertices_selecionados(self):
        matriz = [[0, 1, 0], [1, 0, 1], [0, 1, 0]]
        self.assertTrue(eh_consistente(matriz, [1, 1, None]))
        self.assertFalse(eh_consistente(matriz, [1, 1, 1]))

    def teste_poda_conta_livres_compativeis_mesmo_sem_aresta_entre_eles(self):
        matriz = [
            [0, 1, 1, 1, 0],
            [1, 0, 0, 0, 0],
            [1, 0, 0, 0, 0],
            [1, 0, 0, 0, 0],
            [0, 0, 0, 0, 0],
        ]
        solucao_parcial = [1, None, None, 0, None]
        self.assertTrue(eh_promissora(matriz, solucao_parcial, 2))
        self.assertFalse(eh_promissora(matriz, solucao_parcial, 3))

    def teste_busca_melhora_a_solucao_gulosa(self):
        raiz = Path(__file__).resolve().parents[1]
        matriz = ler_grafo(raiz / "instancias/clique/gulosa_subotima.txt")
        self.assertEqual(solucao_gulosa(matriz), [0, 1])
        self.assertEqual(resolver_clique_maxima(matriz), [2, 3, 4])

    def teste_compara_com_forca_bruta_todos_os_grafos_de_ate_cinco_vertices(self):
        for quantidade in range(6):
            arestas_possiveis = list(combinations(range(quantidade), 2))
            for arestas in product((0, 1), repeat=len(arestas_possiveis)):
                matriz = [[0] * quantidade for _ in range(quantidade)]
                for (vertice, outro), aresta in zip(arestas_possiveis, arestas):
                    matriz[vertice][outro] = matriz[outro][vertice] = aresta

                with self.subTest(quantidade=quantidade, arestas=arestas):
                    clique = resolver_clique_maxima(matriz)
                    self.assertEqual(len(clique), tamanho_clique_por_forca_bruta(matriz))
                    self.assertEqual(len(clique), len(set(clique)))
                    self.assertTrue(all(0 <= vertice < quantidade for vertice in clique))
                    self.assertTrue(
                        all(matriz[vertice][outro] for vertice, outro in combinations(clique, 2))
                    )


class TesteReducoes(unittest.TestCase):
    def teste_grafo_complementar_inverte_apenas_pares_distintos(self):
        matriz = [[0, 1, 0], [1, 0, 0], [0, 0, 0]]
        complementar = [[0, 0, 1], [0, 0, 1], [1, 1, 0]]
        self.assertEqual(grafo_complementar(matriz), complementar)
        self.assertEqual(grafo_complementar(complementar), matriz)

    def teste_sat_para_tres_sat_encadeia_clausulas_com_auxiliares_distintas(self):
        clausulas = [(1, -2, 3, -4, 5), (-1, 2, -3, 4), (2, -5), ()]
        quantidade, reduzidas = reduzir_sat_para_tres_sat(5, clausulas)
        self.assertEqual(quantidade, 8)
        self.assertEqual(
            reduzidas,
            [(1, -2, 6), (-6, 3, 7), (-7, -4, 5), (-1, 2, 8), (-8, -3, 4), (2, -5), ()],
        )

    def teste_reducao_para_clique_preserva_ocorrencias_e_regras_das_arestas(self):
        matriz, ocorrencias = reduzir_tres_sat_para_clique([(1, -2), (1,), (-1, 2)])
        self.assertEqual(ocorrencias, [(0, 1), (0, -2), (1, 1), (2, -1), (2, 2)])
        self.assertEqual(
            matriz,
            [[0, 0, 1, 0, 1], [0, 0, 1, 1, 0], [1, 1, 0, 0, 1], [0, 1, 0, 0, 0], [1, 0, 1, 0, 0]],
        )

    def teste_tres_sat_recupera_atribuicao_valida_com_literal_repetido(self):
        clausulas = [(1, 2), (-1,), (-1, 3)]
        atribuicao = resolver_tres_sat(4, clausulas)
        self.assertEqual(atribuicao, [False, True, False, False])
        self.assertTrue(formula_satisfeita(clausulas, atribuicao))

    def teste_tres_sat_detecta_contradicao_e_clausula_vazia(self):
        self.assertIsNone(resolver_tres_sat(1, [(1,), (-1,)]))
        self.assertIsNone(resolver_tres_sat(1, [(), (1,)]))

    def teste_sat_projeta_atribuicao_e_valida_a_formula_original(self):
        clausulas = [(1, -2, 3, -4, 5), (-1,), (2,), (-3,), (4,), (5,)]
        atribuicao = resolver_satisfatibilidade(5, clausulas)
        self.assertEqual(atribuicao, [False, True, False, True, True])
        self.assertTrue(formula_satisfeita(clausulas, atribuicao))

        clausulas[-1] = (-5,)
        self.assertIsNone(resolver_satisfatibilidade(5, clausulas))
