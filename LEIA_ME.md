# Experimento complementar — como usar

**Objetivo:** estudar crescimento de tempo e eficiência das podas na mesma implementação de Clique Máxima usada nos quatro programas.

## Arquivos do pacote

- `clique_maxima.py`: substitui somente este arquivo na raiz do projeto; mantém a API original e acrescenta o parâmetro opcional `estatisticas=None`.
- `avaliacao_crescente.py`: colocar na raiz do projeto.
- `testes/teste_instrumentacao.py`: adicionar à pasta `testes/`.

**Segurança:** crie uma branch antes de substituir o arquivo existente:

```powershell
git switch -c experimento-metricas
```

## Comandos (PowerShell no VS Code, raiz do projeto)

```powershell
python -X utf8 -m unittest discover -s testes -v
python -X utf8 avaliacao_crescente.py --somente-gerar
python -X utf8 avaliacao_crescente.py --repeticoes 5 --limite 8
```

Para uma segunda medição com 10 repetições:

```powershell
python -X utf8 avaliacao_crescente.py --repeticoes 10 --limite 10
```

Saídas geradas:

- `instancias_experimentais/`: entradas `.txt` determinísticas, que podem integrar a entrega;
- `resultados_experimentais/crescente/resumo_crescente.csv`: estatísticas, resultados e tempos;
- `resultados_experimentais/crescente/medicoes_crescentes.csv`: tempos individuais.

O script produz 20 instâncias (12 de grafos, 6 fórmulas SAT/3-SAT com solução garantida e 2 controles UNSAT). Os mesmos seis grafos são usados em Clique e em Conjunto Independente. As fórmulas maiores são construídas com atribuição satisfatória conhecida. Os controles UNSAT têm contradição direta e **não** devem representar dificuldade elevada.

Cada caso usa limite de tempo por subprocesso: TIMEOUT não indica erro de correção. Evite rodar outras tarefas pesadas durante a coleta.

## Definição dos contadores

- `nos_visitados`: número de chamadas da busca recursiva, incluindo a raiz;
- `ramos_testados`: tentativas de fixar uma decisão 0 ou 1;
- `podas_inconsistencia`: decisões rejeitadas porque os vértices selecionados não formam clique;
- `podas_limite_superior`: decisões consistentes rejeitadas porque |S| + |C| não supera a melhor solução;
- `folhas_completas`: soluções com todas as decisões tomadas e realmente alcançadas pela recursão;
- `melhor_gulosa`: tamanho da clique inicial;
- `melhor_final`: tamanho ótimo encontrado;
- `melhorias`: quantidade de atualizações da melhor solução.

**Importante:** o número de podas conta **ramos descartados**, não o número de nós de uma subárvore que deixaram de ser visitados. Por isso, a palavra “podas” não significa “nós economizados”.

A função gulosa fornece um **limite inferior**, enquanto a promessa usa o limite superior seguro `|S| + |C|`, que pode superestimar a maior extensão válida. Isso adapta a arquitetura da Aula 9 e deve ser explicado no relatório e nos slides.

O tempo da CLI é coletado **sem ativar contadores**; estes são obtidos em uma execução adicional e separada. Assim, a instrumentação não altera a medição por incrementar os contadores da busca. Os arquivos CSV usam `;` e vírgula decimal (compatíveis com Excel em pt-BR).

## Versão

O arquivo `clique_maxima.py` é uma adaptação mínima da versão do commit `c20ea56`. Nenhuma das quatro entradas executáveis nem `reducoes.py` precisa ser alterada. Os testes do projeto devem ser executados novamente após a substituição.
