#!/usr/bin/env python3
"""Compara o mesmo Branch-and-Bound com e sem poda por limite superior.

Execucao na raiz do projeto (apos gerar instancias_experimentais):
    python -X utf8 comparar_podas.py --repeticoes 5 --limite 8

Nao altera os modulos do projeto. Cada medicao roda em um subprocesso
independente; o tempo mede apenas o resolvedor de Clique, sem leitura ou reducao.
"""

import argparse
import csv
import json
import re
import subprocess
import sys
from itertools import combinations
from pathlib import Path
from statistics import median
from time import perf_counter


RAIZ = Path(__file__).resolve().parent
PASTA_INSTANCIAS = RAIZ / "instancias_experimentais"
PASTA_RESULTADOS = RAIZ / "resultados_experimentais" / "comparacao_podas"

# Conjuntos pequenos para a comparacao controlada. Os casos maiores sao opcionais.
CASOS_BASICOS = [
    (problema, f"{pasta}/n{n:02d}_d{densidade:02d}.txt")
    for problema, pasta in (
        ("Clique", "clique"),
        ("Conjunto Independente", "conjunto_independente"),
    )
    for n in (8, 12)
    for densidade in (30, 70)
] + [
    ("3-SAT", "tres_sat/n04_c04.txt"),
    ("3-SAT", "tres_sat/n05_c06.txt"),
    ("SAT", "satisfatibilidade/n04_c03_l04.txt"),
]

CASOS_ADICIONAIS = [
    (problema, f"{pasta}/n16_d{densidade:02d}.txt")
    for problema, pasta in (
        ("Clique", "clique"),
        ("Conjunto Independente", "conjunto_independente"),
    )
    for densidade in (30, 70)
] + [
    ("3-SAT", "tres_sat/n06_c08.txt"),
    ("SAT", "satisfatibilidade/n05_c03_l05.txt"),
]

MODOS = ("com_poda", "sem_poda")
CAMPOS_RESUMO = [
    "problema", "instancia", "vertices_grafo_clique", "tamanho_solucao",
    "tempo_com_poda_ms", "tempo_sem_poda_ms", "fator_tempo_sem_sobre_com",
    "nos_com_poda", "nos_sem_poda", "reducao_percentual_nos",
    "podas_inconsistencia_com", "podas_inconsistencia_sem",
    "podas_limite_superior_com", "podas_limite_superior_sem",
    "repeticoes_com", "repeticoes_sem", "status_com", "status_sem", "observacao",
]
CAMPOS_MEDICOES = ["problema", "instancia", "modo", "repeticao", "tempo_ms"]


def carregar_matriz(problema, caminho):
    from entrada_saida import ler_formula, ler_grafo
    from reducoes import grafo_complementar, reduzir_sat_para_tres_sat, reduzir_tres_sat_para_clique

    if problema == "Clique":
        return ler_grafo(caminho)
    if problema == "Conjunto Independente":
        return grafo_complementar(ler_grafo(caminho))
    if problema in ("SAT", "3-SAT"):
        quantidade, clausulas = ler_formula(
            caminho, maximo_literais=3 if problema == "3-SAT" else None
        )
        if problema == "SAT":
            quantidade, clausulas = reduzir_sat_para_tres_sat(quantidade, clausulas)
        matriz, _ = reduzir_tres_sat_para_clique(clausulas)
        return matriz
    raise ValueError(f"Problema desconhecido: {problema}")


def executar_worker(argumentos):
    import clique_maxima

    matriz = carregar_matriz(argumentos.problema, Path(argumentos.caminho))
    if argumentos.modo == "sem_poda":
        # Desliga SOMENTE a poda por limite superior. Consistencia, ordem,
        # solucao gulosa, ramificacao e atualizacao da melhor permanecem iguais.
        clique_maxima.eh_promissora = lambda matriz, parcial, melhor: True

    if argumentos.tipo == "contar":
        estatisticas = {}
        solucao = clique_maxima.resolver_clique_maxima(matriz, estatisticas)
        if any(matriz[a][b] == 0 for a, b in combinations(solucao, 2)):
            raise RuntimeError("A solucao devolvida nao e uma clique valida.")
        print(json.dumps({
            "vertices_grafo_clique": len(matriz),
            "tamanho_solucao": len(solucao),
            **estatisticas,
        }, ensure_ascii=False))
    else:
        inicio = perf_counter()
        solucao = clique_maxima.resolver_clique_maxima(matriz)
        tempo_ms = (perf_counter() - inicio) * 1000
        print(json.dumps({"tamanho_solucao": len(solucao), "tempo_ms": tempo_ms}))


def executar_subprocesso(problema, caminho, modo, tipo, limite):
    comando = [
        sys.executable, "-X", "utf8", str(Path(__file__).resolve()),
        "--interno", "--problema", problema, "--caminho", str(caminho),
        "--modo", modo, "--tipo", tipo,
    ]
    try:
        processo = subprocess.run(
            comando, capture_output=True, text=True, encoding="utf-8",
            cwd=RAIZ, timeout=limite,
        )
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT"}
    if processo.returncode:
        return {"status": "ERRO", "erro": processo.stderr.strip()[-400:]}
    try:
        return {"status": "OK", **json.loads(processo.stdout)}
    except (ValueError, TypeError) as erro:
        return {"status": "ERRO", "erro": f"Resposta inesperada: {erro}: {processo.stdout[:120]!r}"}


def guardar_csv(caminho, dados, colunas):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    decimais = {"tempo_ms", "tempo_com_poda_ms", "tempo_sem_poda_ms",
                "fator_tempo_sem_sobre_com", "reducao_percentual_nos"}
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=colunas, delimiter=";", extrasaction="ignore")
        escritor.writeheader()
        for linha in dados:
            escritor.writerow({
                coluna: (
                    str(linha.get(coluna, "")).replace(".", ",")
                    if coluna in decimais else linha.get(coluna, "")
                ) for coluna in colunas
            })


def avaliar_caso(problema, nome_instancia, indice, repeticoes, limite, aquecimentos, medicoes):
    caminho = PASTA_INSTANCIAS / nome_instancia
    if not caminho.is_file():
        raise FileNotFoundError(f"Falta a instancia {caminho}; gere-a com avaliacao_crescente.py --somente-gerar")

    resumo = {"problema": problema, "instancia": nome_instancia, "observacao": ""}
    dados = {}
    # Alternancia da primeira condicao entre casos, reduzindo vies de ordem.
    ordem = MODOS if indice % 2 == 0 else tuple(reversed(MODOS))
    for modo in ordem:
        resumo[f"status_{'com' if modo == 'com_poda' else 'sem'}"] = "NAO_EXECUTADO"
        contagem = executar_subprocesso(problema, caminho, modo, "contar", limite)
        if contagem["status"] != "OK":
            dados[modo] = {"status": contagem["status"], "erro": contagem.get("erro", "")}
            continue

        tempos = []
        status = "OK"
        detalhe = ""
        for repeticao in range(-aquecimentos + 1, repeticoes + 1):
            medicao = executar_subprocesso(problema, caminho, modo, "medir", limite)
            if medicao["status"] != "OK":
                status = medicao["status"]
                detalhe = medicao.get("erro", "")
                break
            if medicao["tamanho_solucao"] != contagem["tamanho_solucao"]:
                status = "ERRO"
                detalhe = "Solucao inconstante entre medicoes"
                break
            if repeticao >= 1:
                tempos.append(medicao["tempo_ms"])
                medicoes.append({
                    "problema": problema, "instancia": nome_instancia,
                    "modo": modo, "repeticao": repeticao,
                    "tempo_ms": f"{medicao['tempo_ms']:.6f}",
                })
        dados[modo] = {**contagem, "status": status, "tempos": tempos, "erro": detalhe}

    para_campos = {"com_poda": "com", "sem_poda": "sem"}
    for modo, sufixo in para_campos.items():
        item = dados[modo]
        resumo[f"status_{sufixo}"] = item["status"]
        resumo[f"repeticoes_{sufixo}"] = len(item.get("tempos", []))
        if item["status"] == "OK":
            resumo[f"tempo_{modo}_ms"] = f"{median(item['tempos']):.6f}"
            resumo[f"nos_{sufixo}_poda" if modo == "com_poda" else "nos_sem_poda"] = item["nos_visitados"]
            resumo[f"podas_inconsistencia_{sufixo}"] = item["podas_inconsistencia"]
            resumo[f"podas_limite_superior_{sufixo}"] = item["podas_limite_superior"]
            resumo["vertices_grafo_clique"] = item["vertices_grafo_clique"]
            resumo["tamanho_solucao"] = item["tamanho_solucao"]
        elif item["erro"]:
            resumo["observacao"] += f" {modo}: {item['erro']}"

    a, b = dados["com_poda"], dados["sem_poda"]
    if a["status"] == b["status"] == "OK":
        if a["tamanho_solucao"] != b["tamanho_solucao"]:
            resumo["status_sem"] = "ERRO"
            resumo["observacao"] += " Otimos diferentes; verificar!"
        else:
            resumo["fator_tempo_sem_sobre_com"] = f"{median(b['tempos']) / median(a['tempos']):.3f}"
            if b["nos_visitados"]:
                reducao = 100 * (b["nos_visitados"] - a["nos_visitados"]) / b["nos_visitados"]
                resumo["reducao_percentual_nos"] = f"{reducao:.2f}"

    return resumo


def principal():
    parser = argparse.ArgumentParser(description="Compara Branch-and-Bound com e sem poda por limite superior")
    parser.add_argument("--repeticoes", type=int, default=5)
    parser.add_argument("--aquecimentos", type=int, default=1)
    parser.add_argument("--limite", type=float, default=8.0,
                        help="segundos por chamada do resolvedor; TIMEOUT e registrado")
    parser.add_argument("--ampliado", action="store_true",
                        help="inclui casos maiores, sujeitos a TIMEOUT")
    parser.add_argument("--interno", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--problema", choices=["Clique", "Conjunto Independente", "SAT", "3-SAT"], help=argparse.SUPPRESS)
    parser.add_argument("--caminho", help=argparse.SUPPRESS)
    parser.add_argument("--modo", choices=MODOS, help=argparse.SUPPRESS)
    parser.add_argument("--tipo", choices=["contar", "medir"], help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.interno:
        executar_worker(args)
        return
    if args.repeticoes < 1 or args.aquecimentos < 0 or args.limite <= 0:
        parser.error("Repeticoes >= 1, aquecimentos >= 0, limite > 0.")

    casos = CASOS_BASICOS + (CASOS_ADICIONAIS if args.ampliado else [])
    print(f"Comparando {len(casos)} instancias; {args.repeticoes} medicoes por modo; limite {args.limite:g} s")
    resumo, medicoes = [], []
    for indice, (problema, nome_instancia) in enumerate(casos):
        resultado = avaliar_caso(problema, nome_instancia, indice, args.repeticoes,
                                 args.limite, args.aquecimentos, medicoes)
        resumo.append(resultado)
        ok = resultado.get("status_com") == resultado.get("status_sem") == "OK"
        if ok:
            print(f"{indice+1:2}/{len(casos)} {problema:21} {Path(nome_instancia).stem:17} "
                  f"com={resultado['tempo_com_poda_ms']} ms  "
                  f"sem={resultado['tempo_sem_poda_ms']} ms  "
                  f"nos={resultado['nos_com_poda']}/{resultado['nos_sem_poda']}")
        else:
            print(f"{indice+1:2}/{len(casos)} {problema:21} {Path(nome_instancia).stem:17} "
                  f"com={resultado.get('status_com')}  sem={resultado.get('status_sem')}")
        guardar_csv(PASTA_RESULTADOS / "resumo_comparacao.csv", resumo, CAMPOS_RESUMO)
        guardar_csv(PASTA_RESULTADOS / "medicoes_comparacao.csv", medicoes, CAMPOS_MEDICOES)

    concluidos = sum(r.get("status_com") == r.get("status_sem") == "OK" for r in resumo)
    print(f"\nComparacoes completas: {concluidos}/{len(casos)}")
    print(f"Arquivos em: {PASTA_RESULTADOS}")
    print("O tempo mede somente o resolvedor, sem leitura, reducoes e inicializacao do Python.")
    print("O modo sem_poda preserva a checagem de consistencia e desativa apenas eh_promissora.")


if __name__ == "__main__":
    principal()
