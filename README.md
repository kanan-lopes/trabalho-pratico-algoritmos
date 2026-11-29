# Projeto e Análise de Algoritmos — Trabalho Prático

**Universidade Federal de Ouro Preto (UFOP) · Departamento de Computação · 2026/2**

Implementação em **Python 3** dos problemas **Satisfatibilidade (SAT)**, **3-SAT**, **Clique Máxima** e **Conjunto Independente Máximo**, utilizando um único resolvedor de Clique baseado em **Branch-and-Bound**. Os demais problemas são transformados em Clique por reduções polinomiais.

**Autores:** Kanan Hollerbach Lopes, Rodrigo Santana Chaves e Guilherme Costa.  
**Professor:** Anderson Almeida Ferreira.

## Visão geral

O projeto segue as transformações:

```text
SAT ──redução──> 3-SAT ──redução──> Clique Máxima
                                      ↑
Conjunto Independente ──complemento───┘
```

O resolvedor de Clique utiliza busca em profundidade, ordem fixa de decisões (incluir antes de excluir), solução inicial gulosa e dois critérios de poda:

- **Consistência:** os vértices selecionados precisam ser adjacentes entre si.
- **Limite superior (`eh_promissora`):** um ramo só continua se ainda puder superar a melhor clique conhecida.

A gulosa fornece um **limite inferior inicial**. A poda utiliza o limite superior otimista **`LS = |S| + |C|`**, em que `S` é o conjunto selecionado e `C` reúne os vértices livres adjacentes a todos os selecionados. O limite pode superestimar a melhor extensão possível, mas não a subestima; portanto, é seguro para a busca exata. Trata-se de uma adaptação da estrutura de Branch-and-Bound apresentada na Aula 9 da disciplina.

## Requisitos e instalação

- **Python 3.11 ou superior recomendado** (testado com Python 3.11.9).
- Somente a **biblioteca padrão** do Python; não é necessário instalar dependências com `pip`.
- Git é opcional para executar os programas, mas recomendado para obter atualizações.

Clone o repositório e entre na pasta:

```bash
git clone https://github.com/kanan-lopes/trabalho-pratico-algoritmos.git
cd trabalho-pratico-algoritmos
```

Todos os comandos a seguir devem ser executados **na raiz do projeto**. No Windows, utilize `python` (ou `py`); no Linux/macOS, pode ser necessário utilizar `python3`.

## Executando os quatro programas

Exemplos no Windows (PowerShell):

```powershell
python -X utf8 satisfatibilidade.py instancias/satisfatibilidade/clausulas_longas_sat.txt
python -X utf8 tres_sat.py instancias/tres_sat/linha_zeros_sat.txt
python -X utf8 clique.py instancias/clique/gulosa_subotima.txt
python -X utf8 conjunto_independente.py instancias/conjunto_independente/caminho_cinco.txt
```

O argumento `-X utf8` garante saída UTF-8, especialmente útil no Windows. A execução exibe a solução (ou SAT/UNSAT) e o **tempo em segundos**.

### Formato das entradas

**Grafos (Clique e Conjunto Independente):** a primeira linha indica `n`, seguida por `n` linhas de uma matriz de adjacência `n × n`, com valores `0` ou `1`, diagonal zero e simetria.

```text
3
0 1 0
1 0 1
0 1 0
```

**Fórmulas (SAT e 3-SAT):** a primeira linha indica o número de variáveis. Cada linha seguinte representa uma cláusula, com uma coluna por variável:

- `1`: literal positivo;
- `0`: literal negado;
- `-1`: variável ausente da cláusula.

```text
3
1 0 -1
-1 1 0
```

Nesse exemplo, a fórmula é `(x1 ∨ ¬x2) ∧ (x2 ∨ ¬x3)`. Em **3-SAT**, cada cláusula pode ter **no máximo três literais**. Uma linha formada apenas por `-1` representa uma cláusula vazia (insatisfatível); **uma linha formada por zeros não é vazia**. Fórmulas sem cláusulas são satisfatíveis.

### Instâncias incluídas

Há **três instâncias fixas para cada problema**, totalizando 12 arquivos em `instancias/`:

| Programa | Instância | Resultado esperado |
|---|---|---|
| SAT | `clausulas_longas_sat.txt` | SAT (`0 0 1 0 0`) |
| SAT | `clausula_longa_unsat.txt` | UNSAT |
| SAT | `sem_clausulas.txt` | SAT |
| 3-SAT | `linha_zeros_sat.txt` | SAT (`1 1 0`) |
| 3-SAT | `exemplo_enunciado_unsat.txt` | UNSAT |
| 3-SAT | `clausula_vazia_unsat.txt` | UNSAT |
| Clique | `gulosa_subotima.txt` | Clique `{3, 4, 5}`, tamanho 3 |
| Clique | `exemplo_enunciado.txt` | Clique `{7, 8, 9}`, tamanho 3 |
| Clique | `sem_vertices.txt` | Clique vazia, tamanho 0 |
| Conjunto Independente | `caminho_cinco.txt` | `{1, 3, 5}`, tamanho 3 |
| Conjunto Independente | `grafo_completo.txt` | Tamanho 1 |
| Conjunto Independente | `sem_arestas.txt` | `{1, 2, 3, 4}`, tamanho 4 |

A instância `gulosa_subotima.txt` demonstra que a solução gulosa pode ter tamanho 2, enquanto o Branch-and-Bound encontra a clique ótima de tamanho 3.

## Testes automatizados

Execute a suíte completa:

```powershell
python -X utf8 -m unittest discover -s testes -v
```

A versão validada na máquina de desenvolvimento passou em **21 testes de `unittest`**, incluindo:

- Comparação da Clique Máxima com força bruta nos **1.100 grafos simples rotulados com até cinco vértices**.
- Validação cruzada de **100 fórmulas SAT, 100 fórmulas 3-SAT e 100 grafos** de até sete vértices, com sementes fixas.
- Testes de entrada/saída, casos-limite, reduções, reconstrução de soluções e instrumentação das podas.

Os testes de força bruta são utilizados **somente para conferir a correção**, não na implementação dos quatro resolvedores.

## Avaliação experimental e reprodutibilidade

O repositório inclui os scripts e os CSVs utilizados na análise experimental. Os dados publicados foram coletados em **Windows 11, Intel Core i5-12500H, aproximadamente 16 GB de RAM e Python 3.11.9**. Tempos podem variar em outros equipamentos.

### 1. Instâncias fixas

```powershell
python -X utf8 avaliacao_experimental.py
```

Executa as 12 instâncias com **1 aquecimento e 10 medições por instância**. O tempo corresponde ao informado pela interface dos programas: inclui leitura, reduções e resolução, mas não a inicialização do interpretador nem a impressão final.

Saídas: `resultados_experimentais/resumo.csv` e `resultados_experimentais/medicoes.csv`.

### 2. Instâncias de tamanho crescente

```powershell
python -X utf8 avaliacao_crescente.py --somente-gerar
python -X utf8 avaliacao_crescente.py --repeticoes 10 --limite 10
```

Gera **20 instâncias reproduzíveis** em `instancias_experimentais/`, abrangendo grafos de diferentes tamanhos e densidades, fórmulas SAT/3-SAT e controles UNSAT. Mede tempo, tamanho das entradas, nós visitados e tipos de poda. Os contadores são coletados em **execução separada**, para não interferir diretamente no tempo da interface.

Saídas: `resultados_experimentais/crescente/resumo_crescente.csv` e `medicoes_crescentes.csv`. Na execução documentada, **19 casos terminaram e 1 atingiu o limite de 10 segundos**; `TIMEOUT` não implica resposta incorreta.

### 3. Comparação controlada das podas

```powershell
python -X utf8 comparar_podas.py --repeticoes 5 --limite 8 --ampliado
```

Compara o mesmo Branch-and-Bound **com e sem a poda por limite superior**, mantendo a solução gulosa inicial, a ordem da busca e o teste de consistência. O modo sem poda desativa somente `eh_promissora` no subprocesso experimental; **não altera o resolvedor utilizado normalmente pelos programas**.

Neste experimento, o tempo mede **apenas a chamada ao resolvedor de Clique**, excluindo leitura, reduções e inicialização do Python. Foram realizadas cinco medições por condição, com aquecimento.

Saídas: `resultados_experimentais/comparacao_podas/resumo_comparacao.csv` e `medicoes_comparacao.csv`.

**Resultados observados nas 17 comparações concluídas:**

- Aceleração mediana entre instâncias de **2,10×** com a poda.
- Redução mediana de **88,34% dos nós visitados**.
- Nenhum erro ou timeout na bateria controlada ampliada.

Esses resultados descrevem **as instâncias avaliadas** e não representam garantias gerais de aceleração; a complexidade de pior caso permanece exponencial.

### Significado dos contadores

| Contador | Descrição |
|---|---|
| `nos_visitados` | Chamadas da busca recursiva, incluindo a raiz |
| `ramos_testados` | Tentativas de incluir ou excluir um vértice |
| `podas_inconsistencia` | Ramos descartados por não constituírem clique |
| `podas_limite_superior` | Ramos descartados porque não podem superar a melhor solução |
| `melhor_gulosa` / `melhor_final` | Tamanhos da solução inicial e da melhor solução encontrada |

**Atenção:** uma poda contabiliza uma **ramificação descartada**, não o número de nós que existiriam na subárvore não explorada.

## Organização do código

```text
├── satisfatibilidade.py       # Interface SAT
├── tres_sat.py                # Interface 3-SAT
├── clique.py                  # Interface Clique Máxima
├── conjunto_independente.py   # Interface Conjunto Independente
├── clique_maxima.py           # Branch-and-Bound compartilhado e contadores opcionais
├── reducoes.py                # Reduções polinomiais e reconstrução das soluções
├── entrada_saida.py           # Leitura, validação, saída e medição de tempo
├── avaliacao_experimental.py  # Medições das 12 instâncias fixas
├── avaliacao_crescente.py     # Geração e medição de instâncias crescentes
├── comparar_podas.py          # Comparação controlada com e sem poda
├── instancias/                # 12 instâncias da entrega
├── instancias_experimentais/  # 20 instâncias da avaliação crescente
├── testes/                    # Testes com unittest
└── resultados_experimentais/  # CSVs de resumo e medições
```

## Complexidade e limitações

Seja `V` o número de vértices do grafo entregue ao resolvedor de Clique e `L` o número de ocorrências de literais de uma fórmula:

| Etapa | Tempo | Espaço |
|---|---|---|
| SAT → 3-SAT | `O(m + L)` | `O(m + L)` |
| 3-SAT → Clique | `O(m + L²)` | `O(L²)` |
| Conjunto Independente → complemento | `O(V²)` | `O(V²)` |
| Branch-and-Bound para Clique (pior caso) | `O(V² · 2^V)` | `O(V)` auxiliar, além da matriz `O(V²)` |

As reduções têm custo polinomial, mas a resolução exata de Clique pode ter **tempo exponencial no pior caso**. Para instâncias grandes, a busca também pode atingir o limite de recursão do Python.

## Referências do trabalho

A implementação foi desenvolvida a partir do enunciado **Trabalho Prático — Projeto e Análise de Algoritmos (UFOP, 2026/2)** e dos materiais da disciplina, especialmente **Aula 9 — Branch-and-Bound** e **Aula 7 — Classes de Complexidade**.

Para mais detalhes sobre a estrutura dos experimentos e a instrumentação, consulte [`LEIA_ME.md`](LEIA_ME.md) e os arquivos CSV em `resultados_experimentais/`.