# Regras do projeto — Projeto e Análise de Algoritmos (UFOP)

## Referências e prioridade

1. O enunciado `TrabalhoPratico-2026-2 (2).pdf` define o escopo e os formatos obrigatórios.
2. `Aula9_BranchBound.pdf`, sobretudo páginas 11 e 15, define a estrutura de Branch-and-Bound a preservar.
3. `Aula7_ClassesComplexidade.pdf` é referência conceitual. Suas reduções exemplificativas não substituem as exigidas pelo enunciado.
4. Em caso de conflito ou ambiguidade, registre a interpretação adotada no `README.md`; não altere silenciosamente os requisitos.

## Linguagem e estilo

- Usar Python 3 e somente biblioteca padrão, salvo necessidade justificada.
- Usar nomes descritivos **em português** para arquivos, variáveis, funções, classes e mensagens. Seguir `snake_case` para funções/variáveis.
- Usar comentários curtos e objetivos nos trechos não triviais: redução, limite de poda, recursão, retrocesso e reconstrução de respostas. Não comentar cada linha.
- Priorizar código simples, legível, modular e adequado para apresentação acadêmica. Evitar abstrações e otimizações difíceis de explicar.
- Evitar duplicação: manter **um único resolvedor de Clique Máxima** reutilizável.

## Arquitetura e algoritmos obrigatórios

- Disponibilizar **quatro entradas executáveis**: `satisfatibilidade.py`, `tres_sat.py`, `clique.py` e `conjunto_independente.py`. Compartilhar a lógica central em módulos auxiliares.
- SAT: reduzir para 3-SAT em tempo polinomial; preservar a satisfatibilidade e distinguir variáveis originais de auxiliares. Manter cláusulas de até 3 literais; para cláusulas maiores, usar novas variáveis e encadeamento válido.
- 3-SAT: para cada **ocorrência** de literal, criar um vértice. Criar uma aresta somente entre literais de **cláusulas diferentes** e **não contraditórios**. Encontrar clique máxima; fórmula é SAT se, e somente se, seu tamanho iguala o número de cláusulas. Recuperar e validar a atribuição original.
- Conjunto Independente: construir o grafo complementar (inverter valores fora da diagonal principal) e resolver Clique Máxima nele; recuperar os mesmos identificadores no grafo original.
- Clique: adaptar fielmente o fluxo recursivo da página 11 da Aula 9: solução inicial `gulosa`, solução parcial com decisões livres/0/1, teste de conclusão, função objetivo, ramificação em **profundidade** com ordem fixa, verificação de consistência, verificação de promessa, chamada recursiva e restauração da decisão ao voltar.
- Nomear as funções em português, mantendo correspondência identificável com os conceitos dos slides: `solucao_gulosa`, `eh_completa`, `eh_consistente`, `eh_promissora` e `busca_branch_and_bound` (ou equivalentes claros).
- A solução gulosa fornece um **limite inferior válido**, não um limite superior para corte. A poda de promessa deve usar um **limite superior seguro**, por exemplo: quantidade de vértices selecionados + quantidade de vértices livres adjacentes a todos os selecionados. Cortar apenas quando esse limite não puder superar a melhor clique conhecida.
- Em empates, basta retornar uma solução ótima; não é necessário enumerar todas.

## Entrada, saída e validação

- Grafos: primeira linha = número de vértices; depois, matriz quadrada com `0/1`. Validar tamanho, simetria, diagonal zero e valores.
- SAT/3-SAT: primeira linha = número de variáveis; cada linha posterior é cláusula com uma posição por variável: `1` = literal positivo, `0` = literal negado, `-1` = variável ausente. **Linha com apenas zeros é uma cláusula válida**, não sentinela. Linha com apenas `-1` representa cláusula vazia (UNSAT). Em 3-SAT, rejeitar cláusulas com mais de três literais.
- Tratar também fórmula sem cláusulas como SAT. Variáveis não determinadas pela clique podem receber valor padrão, desde que a fórmula original seja validada.
- Mostrar tempo medido com `time.perf_counter()`, resultado, vértices/clique ou valores-verdade conforme o problema. Não inventar tempos.
- Todas as quatro entradas devem aceitar caminho de arquivo pela linha de comando e apresentar erros de entrada compreensíveis.

## Testes e entregas desta etapa

- Criar no mínimo **três instâncias por problema** (12 no total), incluindo casos SAT/UNSAT e grafos com soluções conhecidas.
- Criar testes automatizados com `unittest` para reduções, reconstrução da resposta, casos-limite e corretude do Clique (comparação com força bruta **somente nos testes pequenos**).
- Executar os testes, corrigir falhas e registrar como reproduzi-los.
- Entregar códigos, instâncias, testes e `README.md` curto com estrutura, execução, decisões e limites. **Não produzir ainda o relatório de até 10 páginas nem os slides**; serão feitos em uma etapa posterior.
