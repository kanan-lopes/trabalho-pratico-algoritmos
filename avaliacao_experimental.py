"""Avaliação experimental dos quatro programas do trabalho prático.

Execute na raiz do projeto: python -X utf8 avaliacao_experimental.py
Produz resultados_experimentais/resumo.csv e medicoes.csv.
"""

import csv
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from statistics import median


RAIZ = Path(__file__).resolve().parent
PASTA_RESULTADOS = RAIZ / "resultados_experimentais"
REPETICOES = 10
AQUECIMENTOS = 1

# Instâncias fixas, com as respostas já verificadas nos testes automatizados.
CASOS = [
    ("SAT", "satisfatibilidade.py", "satisfatibilidade/clausulas_longas_sat.txt",
     ("Resultado: satisfatível (SAT)", "Valores-verdade: x1=0 x2=0 x3=1 x4=0 x5=0")),
    ("SAT", "satisfatibilidade.py", "satisfatibilidade/clausula_longa_unsat.txt",
     ("Resultado: insatisfatível (UNSAT)",)),
    ("SAT", "satisfatibilidade.py", "satisfatibilidade/sem_clausulas.txt",
     ("Resultado: satisfatível (SAT)", "Valores-verdade: x1=0 x2=0 x3=0")),
    ("3-SAT", "tres_sat.py", "tres_sat/linha_zeros_sat.txt",
     ("Resultado: satisfatível (SAT)", "Valores-verdade: x1=1 x2=1 x3=0")),
    ("3-SAT", "tres_sat.py", "tres_sat/exemplo_enunciado_unsat.txt",
     ("Resultado: insatisfatível (UNSAT)",)),
    ("3-SAT", "tres_sat.py", "tres_sat/clausula_vazia_unsat.txt",
     ("Resultado: insatisfatível (UNSAT)",)),
    ("Clique", "clique.py", "clique/gulosa_subotima.txt",
     ("Tamanho: 3", "Vértices: 3 4 5")),
    ("Clique", "clique.py", "clique/exemplo_enunciado.txt",
     ("Tamanho: 3", "Vértices: 7 8 9")),
    ("Clique", "clique.py", "clique/sem_vertices.txt",
     ("Tamanho: 0", "Vértices: (nenhum)")),
    ("Conjunto Independente", "conjunto_independente.py", "conjunto_independente/caminho_cinco.txt",
     ("Tamanho: 3", "Vértices: 1 3 5")),
    ("Conjunto Independente", "conjunto_independente.py", "conjunto_independente/grafo_completo.txt",
     ("Tamanho: 1", "Vértices: 1")),
    ("Conjunto Independente", "conjunto_independente.py", "conjunto_independente/sem_arestas.txt",
     ("Tamanho: 4", "Vértices: 1 2 3 4")),
]


PADRAO_TEMPO = re.compile(r"Tempo de execução:\s*([0-9]+(?:\.[0-9]+)?)\s*s")


def executar_instancia(programa, caminho, esperado):
    comando = [sys.executable, "-X", "utf8", str(RAIZ / programa), str(caminho)]
    processo = subprocess.run(
        comando, cwd=RAIZ, capture_output=True, text=True,
        encoding="utf-8", timeout=60, check=False,
    )
    if processo.returncode != 0:
        raise RuntimeError(
            f"Falha em {caminho.name}: código {processo.returncode}\n{processo.stderr}"
        )
    linhas = processo.stdout.strip().splitlines()
    if tuple(linhas[:-1]) != esperado:
        raise RuntimeError(
            f"Resultado inesperado em {caminho.name}:\n" + "\n".join(linhas)
        )
    if not linhas or not (correspondencia := PADRAO_TEMPO.fullmatch(linhas[-1])):
        raise RuntimeError(f"Tempo de execução ausente em {caminho.name}")
    return float(correspondencia.group(1)) * 1000.0  # segundos -> milissegundos


def tamanho_da_instancia(problema, caminho):
    linhas = caminho.read_text(encoding="utf-8-sig").splitlines()
    quantidade = int(linhas[0].strip())
    campos = {"variaveis": "", "clausulas": "", "literais": "",
              "vertices": "", "arestas": "", "densidade": ""}
    if problema in ("SAT", "3-SAT"):
        clausulas = linhas[1:]
        campos.update({
            "variaveis": quantidade,
            "clausulas": len(clausulas),
            "literais": sum(valor != "-1" for linha in clausulas for valor in linha.split()),
        })
    else:
        matriz = [list(map(int, linha.split())) for linha in linhas[1:]]
        arestas = sum(matriz[i][j] for i in range(quantidade)
                      for j in range(i + 1, quantidade))
        densidade = (2 * arestas / (quantidade * (quantidade - 1))) if quantidade >= 2 else None
        campos.update({
            "vertices": quantidade,
            "arestas": arestas,
            "densidade": "" if densidade is None else f"{densidade:.4f}",
        })
    return campos


def salvar_csv(nome, linhas, cabecalho):
    PASTA_RESULTADOS.mkdir(parents=True, exist_ok=True)
    destino = PASTA_RESULTADOS / nome
    # Padrão brasileiro: separador de colunas ; e vírgula decimal.
    campos_decimais = {"densidade", "mediana_ms", "minimo_ms", "maximo_ms", "tempo_ms"}
    with destino.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=cabecalho, delimiter=";")
        escritor.writeheader()
        for linha in linhas:
            escritor.writerow({
                chave: (valor.replace(".", ",") if chave in campos_decimais and isinstance(valor, str) else valor)
                for chave, valor in linha.items()
            })
    return destino


def principal():
    resumo = []
    medicoes = []
    print(f"Python: {sys.version.split()[0]} | Aquecimentos: {AQUECIMENTOS} | Repetições: {REPETICOES}")
    print("O tempo medido é o informado pelos próprios programas (sem inicialização do Python).\n")
    for indice, (problema, programa, arquivo, esperado) in enumerate(CASOS, 1):
        caminho = RAIZ / "instancias" / arquivo
        if not caminho.is_file():
            raise FileNotFoundError(f"Instância não encontrada: {caminho}")
        for _ in range(AQUECIMENTOS):
            executar_instancia(programa, caminho, esperado)
        tempos = []
        for repeticao in range(1, REPETICOES + 1):
            tempo = executar_instancia(programa, caminho, esperado)
            tempos.append(tempo)
            medicoes.append({
                "problema": problema, "instancia": caminho.name,
                "repeticao": repeticao, "tempo_ms": f"{tempo:.6f}",
            })
        valor_mediano = median(tempos)
        resumo.append({
            "problema": problema, "instancia": caminho.name,
            **tamanho_da_instancia(problema, caminho),
            "resultado": esperado[0],
            "repeticoes": REPETICOES,
            "mediana_ms": f"{valor_mediano:.6f}",
            "minimo_ms": f"{min(tempos):.6f}",
            "maximo_ms": f"{max(tempos):.6f}",
        })
        print(f"{indice:2}/12 | {problema:21} | {caminho.name:29} | mediana = {valor_mediano:.6f} ms")

    campos_resumo = ["problema", "instancia", "variaveis", "clausulas", "literais",
                     "vertices", "arestas", "densidade", "resultado", "repeticoes",
                     "mediana_ms", "minimo_ms", "maximo_ms"]
    campos_medicoes = ["problema", "instancia", "repeticao", "tempo_ms"]
    arquivo_resumo = salvar_csv("resumo.csv", resumo, campos_resumo)
    arquivo_medicoes = salvar_csv("medicoes.csv", medicoes, campos_medicoes)
    print(f"\nConcluído às {datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %z')}.")
    print("Resultados:")
    print(arquivo_resumo)
    print(arquivo_medicoes)
    print("Observação: instâncias muito pequenas podem ter tempos dominados pela leitura e pelos custos fixos.")


if __name__ == "__main__":
    principal()
