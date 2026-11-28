import unittest
from itertools import combinations, product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from testes.teste_interface import executar_programa


QUANTIDADE_CASOS = 100
SEMENTE_SAT = 2301
SEMENTE_TRES_SAT = 2302
SEMENTE_CONJUNTO_INDEPENDENTE = 2303


def gerar_clausula(gerador, quantidade_variaveis, tamanho):
    clausula = [-1] * quantidade_variaveis
    for variavel in gerador.sample(range(quantidade_variaveis), tamanho):
        clausula[variavel] = gerador.choice((0, 1))
    return tuple(clausula)


def gerar_formulas(semente, maximo_literais):
    gerador = Random(semente)
    maximo_variaveis = 6
    yield 0, []
    yield 0, [()]

    # As cláusulas unitárias forçam a primeira cláusula a falso.
    for tamanho in range(1, maximo_literais + 1):
        clausula = gerar_clausula(gerador, maximo_variaveis, tamanho)
        unitarias = []
        for variavel, sinal in enumerate(clausula):
            if sinal != -1:
                unitaria = [-1] * maximo_variaveis
                unitaria[variavel] = 1 - sinal
                unitarias.append(tuple(unitaria))
        yield maximo_variaveis, [clausula, *unitarias]
        yield maximo_variaveis, [clausula, *unitarias[:-1]]

    restantes = QUANTIDADE_CASOS - 2 - 2 * maximo_literais
    for numero in range(restantes):
        quantidade_variaveis = gerador.randint(1, maximo_variaveis)
        limite = min(quantidade_variaveis, maximo_literais)
        clausulas = [
            gerar_clausula(gerador, quantidade_variaveis, gerador.randint(1, limite))
            for _ in range(gerador.randint(0, 4))
        ]
        if numero % 10 == 0:
            clausulas.append((-1,) * quantidade_variaveis)
        yield quantidade_variaveis, clausulas


def atribuicao_satisfaz(clausulas, atribuicao):
    return all(
        any(sinal == valor for sinal, valor in zip(clausula, atribuicao))
        for clausula in clausulas
    )


def satisfativel_por_forca_bruta(quantidade_variaveis, clausulas):
    return any(
        atribuicao_satisfaz(clausulas, atribuicao)
        for atribuicao in product((0, 1), repeat=quantidade_variaveis)
    )


def gerar_grafos(semente):
    gerador = Random(semente)
    parametros = [(0, 0), (1, 0), (7, 0), (7, 1)]
    parametros.extend(
        (gerador.randint(2, 7), gerador.uniform(0.15, 0.85))
        for _ in range(QUANTIDADE_CASOS - len(parametros))
    )
    for quantidade_vertices, probabilidade in parametros:
        matriz = [[0] * quantidade_vertices for _ in range(quantidade_vertices)]
        for vertice, outro in combinations(range(quantidade_vertices), 2):
            aresta = int(gerador.random() < probabilidade)
            matriz[vertice][outro] = matriz[outro][vertice] = aresta
        yield matriz


def conjunto_eh_independente(matriz, vertices):
    return all(matriz[vertice][outro] == 0 for vertice, outro in combinations(vertices, 2))


def tamanho_independente_por_forca_bruta(matriz):
    vertices = range(len(matriz))
    for tamanho in range(len(matriz), -1, -1):
        for subconjunto in combinations(vertices, tamanho):
            if conjunto_eh_independente(matriz, subconjunto):
                return tamanho


def escrever_instancia(caminho, quantidade, linhas):
    texto = [str(quantidade)]
    texto.extend(" ".join(map(str, linha)) for linha in linhas)
    caminho.write_text("\n".join(texto) + "\n", encoding="utf-8")


class TesteValidacaoCruzada(unittest.TestCase):
    def obter_linhas(self, programa, caminho):
        resposta = executar_programa(programa, str(caminho), tempo_limite=60)
        self.assertEqual(resposta.returncode, 0, resposta.stderr)
        return resposta.stdout.splitlines()

    def verificar_atribuicao(self, linha, quantidade_variaveis, clausulas):
        atribuicao = []
        if quantidade_variaveis == 0:
            self.assertEqual(linha, "Valores-verdade: (nenhuma variável)")
        else:
            prefixo = "Valores-verdade: "
            self.assertTrue(linha.startswith(prefixo), linha)
            campos = linha[len(prefixo):].split()
            self.assertEqual(len(campos), quantidade_variaveis)
            for variavel, campo in enumerate(campos, start=1):
                self.assertIn(campo, (f"x{variavel}=0", f"x{variavel}=1"))
                atribuicao.append(int(campo[-1]))
        self.assertTrue(atribuicao_satisfaz(clausulas, atribuicao), linha)

    def verificar_formulas(self, programa, semente, maximo_literais):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "formula.txt"
            casos = gerar_formulas(semente, maximo_literais)
            for numero, (quantidade_variaveis, clausulas) in enumerate(casos, start=1):
                with self.subTest(
                    semente=semente, caso=numero, variaveis=quantidade_variaveis, clausulas=clausulas
                ):
                    esperado = satisfativel_por_forca_bruta(quantidade_variaveis, clausulas)
                    escrever_instancia(caminho, quantidade_variaveis, clausulas)
                    linhas = self.obter_linhas(programa, caminho)
                    if esperado:
                        self.assertEqual(len(linhas), 3, linhas)
                        self.assertEqual(linhas[0], "Resultado: satisfatível (SAT)")
                        self.verificar_atribuicao(linhas[1], quantidade_variaveis, clausulas)
                    else:
                        self.assertEqual(len(linhas), 2, linhas)
                        self.assertEqual(linhas[0], "Resultado: insatisfatível (UNSAT)")

    def teste_sat_contra_tabela_verdade(self):
        self.verificar_formulas("satisfatibilidade.py", SEMENTE_SAT, maximo_literais=6)

    def teste_tres_sat_contra_tabela_verdade(self):
        self.verificar_formulas("tres_sat.py", SEMENTE_TRES_SAT, maximo_literais=3)

    def teste_conjunto_independente_contra_busca_exaustiva(self):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "grafo.txt"
            semente = SEMENTE_CONJUNTO_INDEPENDENTE
            for numero, matriz in enumerate(gerar_grafos(semente), start=1):
                with self.subTest(semente=semente, caso=numero, matriz=matriz):
                    esperado = tamanho_independente_por_forca_bruta(matriz)
                    escrever_instancia(caminho, len(matriz), matriz)
                    linhas = self.obter_linhas("conjunto_independente.py", caminho)
                    self.assertEqual(len(linhas), 3, linhas)
                    self.assertEqual(linhas[0], f"Tamanho: {esperado}")

                    prefixo = "Vértices: "
                    self.assertTrue(linhas[1].startswith(prefixo), linhas[1])
                    texto = linhas[1][len(prefixo):]
                    identificadores = [] if texto == "(nenhum)" else list(map(int, texto.split()))
                    self.assertEqual(len(identificadores), esperado)
                    self.assertEqual(len(set(identificadores)), esperado)
                    self.assertTrue(all(1 <= vertice <= len(matriz) for vertice in identificadores))
                    vertices = [vertice - 1 for vertice in identificadores]
                    self.assertTrue(conjunto_eh_independente(matriz, vertices), linhas[1])
