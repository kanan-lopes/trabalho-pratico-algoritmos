"""Experimentos reproduzíveis com instâncias crescentes e contadores do Branch-and-Bound.

Na raiz do projeto:
    python -X utf8 avaliacao_crescente.py --repeticoes 10 --limite 10

Também é possível gerar somente as instâncias:
    python -X utf8 avaliacao_crescente.py --somente-gerar

Os tempos são os informados pelos quatro programas, sem inicialização do Python.
Contadores são coletados em um processo separado; não alteram as medições de tempo.
"""

import argparse
import csv
import json
import re
import subprocess
import sys
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import median, pstdev


RAIZ = Path(__file__).resolve().parent
PASTA_INSTANCIAS = RAIZ / "instancias_experimentais"
PASTA_RESULTADOS = RAIZ / "resultados_experimentais" / "crescente"
PADRAO_TEMPO = re.compile(r"^Tempo de execução: ([0-9]+(?:\.[0-9]+)?) s$")
PROGRAMAS = {
    "SAT": "satisfatibilidade.py",
    "3-SAT": "tres_sat.py",
    "Clique": "clique.py",
    "Conjunto Independente": "conjunto_independente.py",
}


def salvar_instancia(caminho, quantidade, linhas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    conteudo = [str(quantidade)]
    conteudo.extend(" ".join(str(valor) for valor in linha) for linha in linhas)
    caminho.write_text("\n".join(conteudo) + "\n", encoding="utf-8")


def gerar_grafo(quantidade_vertices, densidade, semente):
    gerador = Random(semente)
    matriz = [[0] * quantidade_vertices for _ in range(quantidade_vertices)]
    for a, b in combinations(range(quantidade_vertices), 2):
        valor = int(gerador.random() < densidade)
        matriz[a][b] = matriz[b][a] = valor
    return matriz


def gerar_formula_sat(quantidade_variaveis, quantidade_clausulas, tamanho, semente):
    """Planta uma atribuição satisfatória e gera cláusulas que a respeitam."""
    gerador = Random(semente)
    atribuicao = [gerador.randint(0, 1) for _ in range(quantidade_variaveis)]
    clausulas = []
    for _ in range(quantidade_clausulas):
        variaveis = gerador.sample(range(quantidade_variaveis), tamanho)
        linha = [-1] * quantidade_variaveis
        for indice in variaveis:
            linha[indice] = gerador.randint(0, 1)
        if not any(linha[indice] == atribuicao[indice] for indice in variaveis):
            indice = gerador.choice(variaveis)
            linha[indice] = atribuicao[indice]
        clausulas.append(linha)
    return clausulas


def metadados(problema, quantidade, linhas):
    if problema in ("SAT", "3-SAT"):
        return {
            "variaveis": quantidade,
            "clausulas": len(linhas),
            "literais": sum(valor != -1 for linha in linhas for valor in linha),
            "vertices": "", "arestas": "", "densidade": "",
        }
    arestas = sum(linhas[i][j] for i in range(quantidade) for j in range(i + 1, quantidade))
    densidade = 2 * arestas / (quantidade * (quantidade - 1)) if quantidade > 1 else 0.0
    return {
        "variaveis": "", "clausulas": "", "literais": "",
        "vertices": quantidade, "arestas": arestas, "densidade": f"{densidade:.4f}",
    }


def gerar_casos():
    """Gera casos reproduzíveis: tamanhos crescentes e controles UNSAT simples."""
    casos = []

    # Os mesmos grafos são usados nas duas tarefas, permitindo comparação pareada.
    for n in (8, 12, 16):
        for probabilidade in (0.30, 0.70):
            densidade_nome = round(probabilidade * 100)
            matriz = gerar_grafo(n, probabilidade, 2303 + 31 * n + densidade_nome)
            for problema, pasta in (("Clique", "clique"), ("Conjunto Independente", "conjunto_independente")):
                caminho = PASTA_INSTANCIAS / pasta / f"n{n:02d}_d{densidade_nome:02d}.txt"
                salvar_instancia(caminho, n, matriz)
                casos.append({
                    "problema": problema, "caminho": caminho,
                    "tipo": "crescimento", "esperado": None,
                    **metadados(problema, n, matriz),
                })

    for n, m in ((4, 4), (5, 6), (6, 8)):
        clausulas = gerar_formula_sat(n, m, 3, 2302 + n * 41)
        caminho = PASTA_INSTANCIAS / "tres_sat" / f"n{n:02d}_c{m:02d}.txt"
        salvar_instancia(caminho, n, clausulas)
        casos.append({
            "problema": "3-SAT", "caminho": caminho,
            "tipo": "crescimento", "esperado": "SAT",
            **metadados("3-SAT", n, clausulas),
        })

    for n, m, k in ((4, 3, 4), (5, 3, 5), (6, 4, 6)):
        clausulas = gerar_formula_sat(n, m, k, 2301 + n * 41)
        caminho = PASTA_INSTANCIAS / "satisfatibilidade" / f"n{n:02d}_c{m:02d}_l{k:02d}.txt"
        salvar_instancia(caminho, n, clausulas)
        casos.append({
            "problema": "SAT", "caminho": caminho,
            "tipo": "crescimento", "esperado": "SAT",
            **metadados("SAT", n, clausulas),
        })

    # Controles fáceis de insatisfatibilidade: NÃO interpretar como casos difíceis.
    for problema, pasta in (("SAT", "satisfatibilidade"), ("3-SAT", "tres_sat")):
        n = 3
        clausulas = [[1, 1, -1], [1, -1, -1], [0, -1, -1]]
        caminho = PASTA_INSTANCIAS / pasta / "controle_unsat.txt"
        salvar_instancia(caminho, n, clausulas)
        casos.append({
            "problema": problema, "caminho": caminho,
            "tipo": "controle", "esperado": "UNSAT",
            **metadados(problema, n, clausulas),
        })
    return casos


def instrumentar_caso(problema, caminho):
    """Executado em subprocesso, para respeitar o limite de tempo dos contadores."""
    from clique_maxima import resolver_clique_maxima
    from entrada_saida import ler_formula, ler_grafo
    from reducoes import grafo_complementar, reduzir_sat_para_tres_sat, reduzir_tres_sat_para_clique

    total_clausulas_reduzidas = ""
    if problema == "Clique":
        matriz = ler_grafo(caminho)
    elif problema == "Conjunto Independente":
        matriz = grafo_complementar(ler_grafo(caminho))
    else:
        n, clausulas = ler_formula(caminho, maximo_literais=3 if problema == "3-SAT" else None)
        if problema == "SAT":
            n, clausulas = reduzir_sat_para_tres_sat(n, clausulas)
        total_clausulas_reduzidas = len(clausulas)
        matriz, _ = reduzir_tres_sat_para_clique(clausulas)

    contadores = {}
    clique = resolver_clique_maxima(matriz, contadores)
    contadores["vertices_grafo_clique"] = len(matriz)
    contadores["clausulas_apos_reducao"] = total_clausulas_reduzidas
    contadores["resultado"] = (
        "SAT" if len(clique) == total_clausulas_reduzidas else "UNSAT"
    ) if problema in ("SAT", "3-SAT") else f"Tamanho: {len(clique)}"
    return contadores


def executar_subprocesso(comando, limite):
    return subprocess.run(
        comando, cwd=RAIZ, capture_output=True, text=True,
        encoding="utf-8", timeout=limite, check=False,
    )


def medir_caso(caso, limite):
    processo = executar_subprocesso(
        [sys.executable, "-X", "utf8", str(RAIZ / PROGRAMAS[caso["problema"]]), str(caso["caminho"])],
        limite,
    )
    if processo.returncode:
        raise RuntimeError(processo.stderr.strip() or f"Código de saída {processo.returncode}")
    linhas = processo.stdout.splitlines()
    if not linhas or not (encontrado := PADRAO_TEMPO.fullmatch(linhas[-1])):
        raise ValueError(f"Tempo ausente na saída: {processo.stdout!r}")

    if caso["problema"] in ("SAT", "3-SAT"):
        observado = "UNSAT" if linhas[0].endswith("(UNSAT)") else "SAT" if linhas[0].endswith("(SAT)") else "INVÁLIDO"
        if caso["esperado"] != observado:
            raise ValueError(f"Esperado {caso['esperado']}; obtido {observado}")
    else:
        observado = linhas[0]
        if not observado.startswith("Tamanho: "):
            raise ValueError(f"Resultado inesperado: {observado}")
    return float(encontrado.group(1)) * 1000, observado


def salvar_csv(caminho, linhas, campos):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    decimais = {"densidade", "tempo_ms", "mediana_ms", "minimo_ms", "maximo_ms", "desvio_ms"}
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, delimiter=";", extrasaction="ignore")
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow({
                campo: (str(linha.get(campo, "")).replace(".", ",") if campo in decimais
                        else linha.get(campo, ""))
                for campo in campos
            })


def principal():
    if len(sys.argv) == 4 and sys.argv[1] == "--instrumentar":
        print(json.dumps(instrumentar_caso(sys.argv[2], Path(sys.argv[3])), ensure_ascii=False))
        return

    analisador = argparse.ArgumentParser(description="Instâncias crescentes e contadores do Branch-and-Bound")
    analisador.add_argument("--repeticoes", type=int, default=5, help="medições por instância (padrão: 5)")
    analisador.add_argument("--aquecimentos", type=int, default=1, help="execuções não medidas (padrão: 1)")
    analisador.add_argument("--limite", type=float, default=8.0, help="segundos máximos por execução (padrão: 8)")
    analisador.add_argument("--somente-gerar", action="store_true", help="gera entradas sem executar os programas")
    argumentos = analisador.parse_args()
    if argumentos.repeticoes < 1 or argumentos.aquecimentos < 0 or argumentos.limite <= 0:
        analisador.error("Use repetições >= 1, aquecimentos >= 0 e limite > 0.")

    casos = gerar_casos()
    print(f"Instâncias geradas: {len(casos)}, em {PASTA_INSTANCIAS}")
    if argumentos.somente_gerar:
        return

    colunas = [
        "problema", "instancia", "tipo", "variaveis", "clausulas", "literais", "vertices", "arestas", "densidade",
        "vertices_grafo_clique", "clausulas_apos_reducao", "resultado", "repeticoes_realizadas",
        "mediana_ms", "minimo_ms", "maximo_ms", "desvio_ms", "nos_visitados", "ramos_testados",
        "podas_inconsistencia", "podas_limite_superior", "folhas_completas", "melhorias",
        "melhor_gulosa", "melhor_final", "status", "observacao",
    ]
    resumo, medicoes = [], []
    for indice, caso in enumerate(casos, start=1):
        base = {chave: valor for chave, valor in caso.items() if chave not in ("caminho", "esperado")}
        base["instancia"] = str(caso["caminho"].relative_to(PASTA_INSTANCIAS)).replace("\\", "/")
        base.update({"repeticoes_realizadas": 0, "status": "OK", "observacao": ""})
        try:
            instrumentado = executar_subprocesso(
                [sys.executable, "-X", "utf8", str(Path(__file__).resolve()),
                 "--instrumentar", caso["problema"], str(caso["caminho"])], argumentos.limite
            )
            if instrumentado.returncode:
                raise RuntimeError(instrumentado.stderr.strip())
            contadores = json.loads(instrumentado.stdout)
            base.update(contadores)
            if caso["esperado"] and contadores["resultado"] != caso["esperado"]:
                raise ValueError("Resultados instrumentados diferentes do esperado")

            for _ in range(argumentos.aquecimentos):
                _, observado = medir_caso(caso, argumentos.limite)
                if observado != contadores["resultado"]:
                    raise ValueError("Resultado da CLI diferente do resultado instrumentado")

            tempos = []
            for repeticao in range(1, argumentos.repeticoes + 1):
                tempo, observado = medir_caso(caso, argumentos.limite)
                if observado != contadores["resultado"]:
                    raise ValueError("Resultados inconsistentes entre execuções")
                tempos.append(tempo)
                base["repeticoes_realizadas"] = len(tempos)
                medicoes.append({
                    "problema": caso["problema"], "instancia": base["instancia"],
                    "repeticao": repeticao, "tempo_ms": f"{tempo:.6f}",
                })
            base.update({
                "repeticoes_realizadas": len(tempos),
                "mediana_ms": f"{median(tempos):.6f}",
                "minimo_ms": f"{min(tempos):.6f}",
                "maximo_ms": f"{max(tempos):.6f}",
                "desvio_ms": f"{pstdev(tempos):.6f}",
            })
            print(f"{indice:2}/{len(casos)} {caso['problema']:21s} {caso['caminho'].stem:20s} "
                  f"{base['mediana_ms']} ms | nós={base['nos_visitados']} "
                  f"| cortes={base['podas_inconsistencia'] + base['podas_limite_superior']}")
        except subprocess.TimeoutExpired:
            base["status"] = "TIMEOUT"
            base["observacao"] = f"Execução excedeu {argumentos.limite:g} s; não é prova de incorreção"
            print(f"{indice:2}/{len(casos)} {caso['problema']:21s} {caso['caminho'].stem:20s} TIMEOUT")
        except (RuntimeError, ValueError, OSError, KeyError) as erro:
            base["status"] = "ERRO"
            base["observacao"] = str(erro).replace("\n", " ")[:250]
            print(f"{indice:2}/{len(casos)} {caso['problema']:21s} {caso['caminho'].stem:20s} ERRO: {erro}")
        resumo.append(base)
        # Guarda resultados parciais mesmo se uma instância falhar.
        salvar_csv(PASTA_RESULTADOS / "resumo_crescente.csv", resumo, colunas)
        salvar_csv(PASTA_RESULTADOS / "medicoes_crescentes.csv", medicoes,
                   ["problema", "instancia", "repeticao", "tempo_ms"])

    print("\nResumo:")
    print(f"  OK: {sum(r['status']=='OK' for r in resumo)}")
    print(f"  TIMEOUT: {sum(r['status']=='TIMEOUT' for r in resumo)}")
    print(f"  ERRO: {sum(r['status']=='ERRO' for r in resumo)}")
    print(f"Resultados em: {PASTA_RESULTADOS}")
    print("O tempo da CLI não inclui a contagem; os contadores são obtidos em execução separada.")


if __name__ == "__main__":
    principal()
