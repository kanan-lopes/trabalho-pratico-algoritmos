import unittest
from itertools import combinations, product

from clique_maxima import resolver_clique_maxima


class TesteInstrumentacao(unittest.TestCase):
    def teste_instrumentacao_nao_altera_as_respostas(self):
        for quantidade in range(6):
            pares = list(combinations(range(quantidade), 2))
            for arestas in product((0, 1), repeat=len(pares)):
                matriz = [[0] * quantidade for _ in range(quantidade)]
                for (a, b), aresta in zip(pares, arestas):
                    matriz[a][b] = matriz[b][a] = aresta

                estatisticas = {}
                sem_contadores = resolver_clique_maxima(matriz)
                com_contadores = resolver_clique_maxima(matriz, estatisticas)

                self.assertEqual(sem_contadores, com_contadores)
                self.assertEqual(estatisticas["melhor_final"], len(com_contadores))
                self.assertLessEqual(estatisticas["melhor_gulosa"], len(com_contadores))
                self.assertEqual(
                    estatisticas["ramos_testados"],
                    estatisticas["nos_visitados"] - 1
                    + estatisticas["podas_inconsistencia"]
                    + estatisticas["podas_limite_superior"],
                )
                self.assertGreaterEqual(estatisticas["folhas_completas"], 0)
                self.assertGreaterEqual(estatisticas["nos_visitados"], 1)

    def teste_gulosa_e_otima_nao_se_confundem(self):
        matriz = [
            [0, 1, 0, 0, 0],
            [1, 0, 0, 0, 0],
            [0, 0, 0, 1, 1],
            [0, 0, 1, 0, 1],
            [0, 0, 1, 1, 0],
        ]
        contadores = {}
        self.assertEqual(resolver_clique_maxima(matriz, contadores), [2, 3, 4])
        self.assertEqual(contadores["melhor_gulosa"], 2)
        self.assertEqual(contadores["melhor_final"], 3)
        self.assertEqual(contadores["melhorias"], 1)


if __name__ == "__main__":
    unittest.main()
