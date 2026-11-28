import sys
from pathlib import Path
from time import perf_counter


def ler_quantidade(arquivo, elemento):
    campos = arquivo.readline().split()
    if len(campos) == 1 and campos[0].isdecimal():
        try:
            return int(campos[0])
        except ValueError as erro:
            raise ValueError(f"Linha 1: a quantidade de {elemento} é grande demais.") from erro
    raise ValueError(f"Linha 1: informe a quantidade de {elemento} como inteiro não negativo.")


def ler_grafo(caminho):
    with open(caminho, encoding="utf-8-sig") as arquivo:
        quantidade_vertices = ler_quantidade(arquivo, "vértices")
        matriz = []
        for numero_linha, linha in enumerate(arquivo, start=2):
            if len(matriz) == quantidade_vertices:
                raise ValueError(
                    f"Linha {numero_linha}: linha excedente na matriz de adjacência."
                )
            campos = linha.split()
            if len(campos) != quantidade_vertices:
                raise ValueError(f"Linha {numero_linha}: esperados {quantidade_vertices} valores.")
            if any(campo not in ("0", "1") for campo in campos):
                raise ValueError(f"Linha {numero_linha}: use apenas 0 ou 1 na matriz.")
            matriz.append([int(campo) for campo in campos])

    if len(matriz) != quantidade_vertices:
        raise ValueError(f"Esperadas {quantidade_vertices} linhas na matriz, lidas {len(matriz)}.")
    for vertice, linha in enumerate(matriz):
        if linha[vertice] != 0:
            raise ValueError(f"A diagonal da matriz deve ser zero no vértice {vertice + 1}.")
        for outro in range(vertice):
            if linha[outro] != matriz[outro][vertice]:
                raise ValueError(
                    f"A matriz deve ser simétrica entre os vértices {outro + 1} e {vertice + 1}."
                )
    return matriz


def ler_formula(caminho, maximo_literais=None):
    with open(caminho, encoding="utf-8-sig") as arquivo:
        quantidade_variaveis = ler_quantidade(arquivo, "variáveis")
        clausulas = []
        for numero_linha, linha in enumerate(arquivo, start=2):
            campos = linha.split()
            if len(campos) != quantidade_variaveis:
                raise ValueError(
                    f"Linha {numero_linha}: esperados {quantidade_variaveis} valores."
                )

            clausula = []
            for variavel, campo in enumerate(campos, start=1):
                if campo == "1":
                    clausula.append(variavel)
                elif campo == "0":
                    clausula.append(-variavel)
                elif campo != "-1":
                    raise ValueError(f"Linha {numero_linha}, coluna {variavel}: use -1, 0 ou 1.")
            if maximo_literais is not None and len(clausula) > maximo_literais:
                raise ValueError(
                    f"Linha {numero_linha}: a cláusula admite até {maximo_literais} literais."
                )
            clausulas.append(tuple(clausula))
    return quantidade_variaveis, clausulas


def exibir_vertices(vertices):
    print(f"Tamanho: {len(vertices)}")
    identificadores = " ".join(str(vertice + 1) for vertice in vertices)
    print(f"Vértices: {identificadores or '(nenhum)'}")


def exibir_atribuicao(atribuicao):
    if atribuicao is None:
        print("Resultado: insatisfatível (UNSAT)")
        return

    print("Resultado: satisfatível (SAT)")
    valores = " ".join(
        f"x{variavel}={int(valor)}" for variavel, valor in enumerate(atribuicao, start=1)
    )
    print(f"Valores-verdade: {valores or '(nenhuma variável)'}")


def executar(resolver_instancia, exibir_resultado):
    if len(sys.argv) != 2:
        nome_programa = Path(sys.argv[0]).name
        print(f"Uso: python3 {nome_programa} caminho/instancia.txt", file=sys.stderr)
        return 2

    caminho = sys.argv[1]
    inicio = perf_counter()
    try:
        resultado = resolver_instancia(caminho)
    except FileNotFoundError:
        mensagem = f"Arquivo não encontrado: {caminho!r}."
    except OSError:
        mensagem = f"Erro ao ler o arquivo {caminho!r}."
    except UnicodeDecodeError:
        mensagem = f"O arquivo {caminho!r} deve estar em UTF-8."
    except ValueError as erro:
        mensagem = f"Entrada inválida: {erro}"
    except RecursionError:
        print("A busca excedeu o limite de recursão do Python.", file=sys.stderr)
        return 1
    else:
        tempo = perf_counter() - inicio
        exibir_resultado(resultado)
        print(f"Tempo de execução: {tempo:.9f} s")
        return 0

    print(mensagem, file=sys.stderr)
    return 2
