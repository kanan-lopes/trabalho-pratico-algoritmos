# Projeto e Análise de Algoritmos · UFOP

Quatro programas em Python 3 com biblioteca padrão. Execute os comandos na raiz do projeto.

```sh
python3 satisfatibilidade.py instancias/satisfatibilidade/clausulas_longas_sat.txt
python3 tres_sat.py instancias/tres_sat/linha_zeros_sat.txt
python3 clique.py instancias/clique/gulosa_subotima.txt
python3 conjunto_independente.py instancias/conjunto_independente/caminho_cinco.txt
```

## Arquivos e formatos

- `satisfatibilidade.py`, `tres_sat.py`, `clique.py` e `conjunto_independente.py` são as entradas executáveis.
- `clique_maxima.py` contém o Branch-and-Bound. `reducoes.py` contém as reduções e a reconstrução das atribuições. `entrada_saida.py` lê, valida e apresenta os resultados.
- `instancias/` tem três arquivos por programa. `testes/` verifica as reduções, as respostas via linha de comando, os casos-limite e a clique máxima por força bruta em todos os 1.100 grafos simples rotulados de até cinco vértices. `AGENTS.md` registra as regras do projeto.

Os arquivos são lidos em UTF-8. Para grafos, a primeira linha tem a quantidade de vértices, seguida pela matriz simétrica de `0` e `1` com diagonal zero. Os vértices são exibidos a partir de `1`, na ordem da matriz. Para fórmulas, a primeira linha tem a quantidade de variáveis. Cada linha seguinte contém uma posição por variável, com `1` para um literal positivo, `0` para um literal negado e `-1` para ausência. Em 3-SAT, cada cláusula admite até três literais.

Uma linha só de zeros é uma cláusula com todas as variáveis negadas. Uma linha só de `-1` representa uma cláusula vazia. Com zero variáveis, uma linha em branco após o cabeçalho representa uma cláusula vazia de zero colunas. Uma fórmula sem cláusulas é satisfatível, com valor padrão `0` para as variáveis livres. Erros de entrada saem em `stderr` com código `2`. O tempo é medido com `perf_counter()` da leitura até o cálculo e a validação da resposta, em segundos.

## Testes

A validação cruzada executa 100 fórmulas SAT, 100 fórmulas 3-SAT e 100 grafos simples de até sete vértices, com as sementes `2301`, `2302` e `2303`, respectivamente. As fórmulas cobrem cláusulas vazias e de vários tamanhos, até seis literais no SAT. Tabelas-verdade conferem SAT/UNSAT e as atribuições retornadas. Para Conjunto Independente, a enumeração de subconjuntos confere o tamanho ótimo e a matriz original confirma a ausência de arestas.

Os casos usam arquivos temporários. Os subprocessos de teste usam o modo UTF-8 (`-X utf8`), com limite de 60 segundos por caso na validação cruzada.

Na raiz, execute a suíte completa com o primeiro comando ou apenas a validação cruzada com o segundo.

```sh
python3 -m unittest discover -s testes -v
python3 -m unittest -v testes.teste_validacao_cruzada
```

## Algoritmos e decisões

- **Clique.** A busca segue as páginas 11 e 15 do PDF da Aula 9. A solução inicial gulosa visita os vértices na ordem do arquivo. A busca em profundidade mantém decisões livres, `1` e `0`, testa a conclusão e compara o tamanho da clique com o da melhor solução. A ordem é fixa, com inclusão antes da exclusão, e a decisão volta a ficar livre após cada ramo.
- **Poda.** `eh_consistente` verifica todas as arestas da clique parcial. `eh_promissora` soma os selecionados aos vértices livres adjacentes a todos eles. Toda extensão válida usa um subconjunto desses livres. O ramo é explorado quando esse limite superior supera o tamanho da melhor clique conhecida.
- **3-SAT → Clique.** Há um vértice por ocorrência. Arestas ligam ocorrências compatíveis de cláusulas diferentes. Uma atribuição satisfatória permite escolher um literal verdadeiro por cláusula, formando uma clique. Uma clique desse tamanho fornece uma escolha compatível por cláusula. O programa recupera os valores, preenche os livres com `0` e valida a fórmula.
- **SAT → 3-SAT.** Uma cláusula de tamanho `k > 3` vira `k − 2` cláusulas encadeadas por `k − 3` variáveis auxiliares novas. Se todos os literais originais forem falsos, o encadeamento força os auxiliares até violar a última cláusula. Quando algum literal é verdadeiro, os auxiliares podem indicar que todos os literais já processados são falsos, satisfazendo a cadeia. A atribuição é projetada nas variáveis originais e validada na fórmula de entrada.
- **Conjunto Independente → Clique.** O complemento inverte as entradas fora da diagonal. Um conjunto independente no grafo original é uma clique no complemento com os mesmos vértices.

## Resultados esperados

Cada nome abaixo corresponde a um arquivo `.txt` em `instancias/<programa>/`. Os valores aparecem na ordem `x1`, `x2`, …

| Programa | Instância | Resultado esperado |
| --- | --- | --- |
| `satisfatibilidade` | `clausulas_longas_sat` | SAT, valores `0 0 1 0 0` |
| `satisfatibilidade` | `clausula_longa_unsat` | UNSAT |
| `satisfatibilidade` | `sem_clausulas` | SAT, valores `0 0 0` |
| `tres_sat` | `linha_zeros_sat` | SAT, valores `1 1 0` |
| `tres_sat` | `exemplo_enunciado_unsat` | UNSAT |
| `tres_sat` | `clausula_vazia_unsat` | UNSAT |
| `clique` | `gulosa_subotima` | Tamanho 3, vértices `3 4 5` |
| `clique` | `exemplo_enunciado` | Tamanho 3, vértices `7 8 9` |
| `clique` | `sem_vertices` | Tamanho 0, conjunto vazio |
| `conjunto_independente` | `caminho_cinco` | Tamanho 3, vértices `1 3 5` |
| `conjunto_independente` | `grafo_completo` | Tamanho 1, vértice `1` escolhido entre os ótimos |
| `conjunto_independente` | `sem_arestas` | Tamanho 4, vértices `1 2 3 4` |

## Complexidade e limites

`V` é o número de vértices da matriz da etapa. `n`, `m` e `L` são as quantidades de variáveis, cláusulas e ocorrências da fórmula na etapa indicada. No SAT, os valores da fórmula reduzida incluem as auxiliares. Os custos de espaço incluem as estruturas construídas pela etapa.

| Etapa | Tempo | Espaço |
| --- | --- | --- |
| Leitura e validação de grafo | `O(V²)` | `O(V²)` |
| Leitura e validação de fórmula | `O(1 + m(n + 1))` | `O(n + m + L)` |
| SAT → 3-SAT | `O(m + L)` | `O(m + L)` |
| 3-SAT → Clique, com `V = L` | `O(m + L²)` | `O(L² + L)` |
| Conjunto Independente → complemento | `O(V²)` | `O(V²)` |
| Clique gulosa inicial | `O(V²)` | `O(V)` auxiliar |
| Branch-and-Bound | `O(V² · 2^V)` no pior caso | `O(V)` auxiliar, além da matriz |
| Reconstrução e validação em 3-SAT | `O(n + m + L)` | `O(n)` |
| Projeção e validação em SAT | `O(n + m + L)` | `O(n)` |
| Conversão dos identificadores dos vértices | `O(V)` | `O(V)` |

A árvore de busca tem até `O(2^V)` nós, com verificação de até `O(V²)` por nó. Instâncias grandes podem exigir tempo exponencial e memória quadrática para a matriz. Se a busca atingir o limite de recursão do Python, o programa informa o erro e sai com código `1`.
