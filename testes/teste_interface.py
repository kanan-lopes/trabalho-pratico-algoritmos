import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


RAIZ = Path(__file__).resolve().parents[1]


def executar_programa(programa, *argumentos, tempo_limite=10):
    return subprocess.run(
        [sys.executable, "-X", "utf8", programa, *argumentos],
        cwd=RAIZ,
        capture_output=True,
        encoding="utf-8",
        timeout=tempo_limite,
    )


class TesteInterface(unittest.TestCase):
    def verificar_saida(self, resposta, linhas_esperadas):
        self.assertEqual(resposta.returncode, 0, resposta.stderr)
        self.assertEqual(resposta.stderr, "")
        linhas = resposta.stdout.splitlines()
        self.assertEqual(linhas[:-1], linhas_esperadas)
        tempo = linhas[-1]
        self.assertRegex(tempo, r"^Tempo de execução: [0-9]+\.[0-9]{9} s$")
        self.assertGreater(float(tempo.split()[-2]), 0)

    def teste_as_doze_instancias_entregues(self):
        satisfativel = "Resultado: satisfatível (SAT)"
        insatisfativel = "Resultado: insatisfatível (UNSAT)"
        casos = {
            "satisfatibilidade": {
                "clausulas_longas_sat": [
                    satisfativel,
                    "Valores-verdade: x1=0 x2=0 x3=1 x4=0 x5=0",
                ],
                "clausula_longa_unsat": [insatisfativel],
                "sem_clausulas": [satisfativel, "Valores-verdade: x1=0 x2=0 x3=0"],
            },
            "tres_sat": {
                "linha_zeros_sat": [satisfativel, "Valores-verdade: x1=1 x2=1 x3=0"],
                "exemplo_enunciado_unsat": [insatisfativel],
                "clausula_vazia_unsat": [insatisfativel],
            },
            "clique": {
                "gulosa_subotima": ["Tamanho: 3", "Vértices: 3 4 5"],
                "exemplo_enunciado": ["Tamanho: 3", "Vértices: 7 8 9"],
                "sem_vertices": ["Tamanho: 0", "Vértices: (nenhum)"],
            },
            "conjunto_independente": {
                "caminho_cinco": ["Tamanho: 3", "Vértices: 1 3 5"],
                "grafo_completo": ["Tamanho: 1", "Vértices: 1"],
                "sem_arestas": ["Tamanho: 4", "Vértices: 1 2 3 4"],
            },
        }
        for programa, instancias in casos.items():
            for instancia, linhas in instancias.items():
                with self.subTest(programa=programa, instancia=instancia):
                    caminho = f"instancias/{programa}/{instancia}.txt"
                    resposta = executar_programa(f"{programa}.py", caminho)
                    self.verificar_saida(resposta, linhas)

    def teste_aceita_formula_de_zero_variaveis_com_ou_sem_clausula(self):
        casos = [
            ("0\n", ["Resultado: satisfatível (SAT)", "Valores-verdade: (nenhuma variável)"]),
            ("0\n\n", ["Resultado: insatisfatível (UNSAT)"]),
        ]
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "instância de zero variáveis.txt"
            for conteudo, linhas in casos:
                caminho.write_text(conteudo, encoding="utf-8")
                for programa in ("satisfatibilidade.py", "tres_sat.py"):
                    with self.subTest(programa=programa, conteudo=conteudo):
                        self.verificar_saida(executar_programa(programa, str(caminho)), linhas)

    def teste_rejeita_grafos_invalidos(self):
        casos = [
            ("2\n0 0\n", "Esperadas 2 linhas"),
            ("0\n0\n", "linha excedente"),
            ("2\n0\n0 0\n", "esperados 2 valores"),
            ("2\n0 1\n0 0\n", "simétrica"),
            ("1\n1\n", "diagonal"),
            ("1\n2\n", "use apenas 0 ou 1"),
        ]
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "grafo.txt"
            for conteudo, mensagem in casos:
                with self.subTest(conteudo=conteudo):
                    caminho.write_text(conteudo, encoding="utf-8")
                    resposta = executar_programa("clique.py", str(caminho))
                    self.assertEqual(resposta.returncode, 2)
                    self.assertIn(mensagem, resposta.stderr)
                    self.assertEqual(resposta.stdout, "")

    def teste_rejeita_formulas_invalidas(self):
        casos = [
            ("satisfatibilidade.py", "", "Linha 1"),
            ("satisfatibilidade.py", "-1\n", "inteiro não negativo"),
            ("satisfatibilidade.py", "2\n1\n", "esperados 2 valores"),
            ("satisfatibilidade.py", "1\n2\n", "use -1, 0 ou 1"),
            ("tres_sat.py", "4\n0 1 0 1\n", "até 3 literais"),
        ]
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "formula.txt"
            for programa, conteudo, mensagem in casos:
                with self.subTest(conteudo=conteudo):
                    caminho.write_text(conteudo, encoding="utf-8")
                    resposta = executar_programa(programa, str(caminho))
                    self.assertEqual(resposta.returncode, 2)
                    self.assertIn(mensagem, resposta.stderr)
                    self.assertEqual(resposta.stdout, "")

    def teste_rejeita_quantidade_incorreta_de_argumentos(self):
        for argumentos in ((), ("grafo.txt", "outro.txt")):
            with self.subTest(argumentos=argumentos):
                resposta = executar_programa("clique.py", *argumentos)
                self.assertEqual(resposta.returncode, 2)
                self.assertIn("Uso: python3 clique.py", resposta.stderr)

    def teste_informa_arquivo_ausente_e_codificacao_invalida(self):
        with TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "grafo.txt"
            resposta = executar_programa("conjunto_independente.py", str(caminho))
            self.assertEqual(resposta.returncode, 2)
            self.assertIn("Arquivo não encontrado", resposta.stderr)

            caminho.write_bytes(b"\xff")
            resposta = executar_programa("conjunto_independente.py", str(caminho))
            self.assertEqual(resposta.returncode, 2)
            self.assertIn("UTF-8", resposta.stderr)
