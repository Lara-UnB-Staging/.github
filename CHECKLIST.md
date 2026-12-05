# Checklist de repositório do LARA

Use esta lista antes de considerar um repositório pronto para uso, colaboração ou publicação. Cada item se responde
com **sim** ou **não**.

- **Obrigatório** — sem ele, outra pessoa não consegue usar o projeto. A verificação automática **não aprova** o
  *pull request* enquanto faltar.
- **Recomendado** — deixa o projeto melhor. A verificação **avisa**, mas não bloqueia.
- **Auto.** = conferido automaticamente pela [verificação do LARA](CONTRIBUTING.md#verificação-automática).

| # | Pergunta | Nível | Auto. | Como cumprir rápido |
|---|---|---|---|---|
| 1 | O `README.md` explica em poucas linhas **o que é** o projeto e o seu contexto no LARA? | Obrigatório | sim | Comece pelo README do [repositório modelo](https://github.com/Lara-UnB-Staging/modelo-repositorio) |
| 2 | Há **passos para instalar e rodar** do zero (dependências, comandos)? | Obrigatório | sim | Seções "Como instalar" e "Como rodar" no README |
| 3 | A **estrutura de pastas** está resumida no README? | Recomendado | sim | Seção "Estrutura" com uma linha por pasta |
| 4 | Há um arquivo **`LICENSE`** na raiz? | Obrigatório | sim | No GitHub: *Add file → Create new file → LICENSE → Choose a license template* |
| 5a | O repositório tem **descrição** curta? | Obrigatório | sim | Engrenagem ao lado de *About* |
| 5b | Tem **topics** (linguagem, hardware, área)? | Recomendado | sim | Mesmo lugar: campo *Topics* |
| 6 | Há um **`.gitignore`** adequado (builds, caches, ambientes virtuais)? | Obrigatório | sim | Já vem no modelo para Python, C/C++ e ROS 2 |
| 7 | **Nenhum segredo** (senha, token, chave privada) no código? | Obrigatório | sim | Use variáveis de ambiente e um arquivo de exemplo (item 8) |
| 8 | Se o projeto usa configuração local, há um **exemplo sem valores reais** (`.env.example`, `config.example.yaml`)? | Recomendado | sim | Copie o arquivo real, troque os valores por exemplos |
| 9 | Há **guia de contribuição**? | Herdado | sim | Já vale para todos: [CONTRIBUTING.md](CONTRIBUTING.md) |
| 10 | Há **código de conduta**? | Herdado | sim | Já vale para todos: [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) |
| 11 | Há **modelos de *issue* e *pull request***? | Herdado | sim | Já valem para todos (pasta `ISSUE_TEMPLATE` desta organização) |
| 12 | Há **verificação automática** ligada? | Obrigatório | sim | Aba *Actions* → *New workflow* → **Qualidade LARA** |
| 13 | **Hardware, interfaces ou tópicos** (pinagem, protocolo, nós ROS) estão documentados? | Recomendado | sim | Seção "Hardware e interfaces" no README ou em `docs/` |
| 14 | A **branch principal** está limpa e estável (sem experimentos soltos)? | Recomendado | — | Trabalhe em *branches* e junte por *pull request* |
| 15 | O README diz em que **ambiente o projeto funciona** (sistema, ROS, Python, placa) e, se for versão sem suporte, **por quê**? | Obrigatório se usa ROS 1 ou Python 2; recomendado nos outros | sim | Seção "Ambiente testado" do README modelo |
| 16 | Há **demonstração**: foto, GIF, vídeo, gráfico ou saída real mostrando o projeto funcionando? | Recomendado | sim | Seção "Demonstração" no README; imagens em `docs/midia/` |
| 17 | Há **como citar** (`CITATION.cff`)? | Recomendado | sim | Copie do modelo; o GitHub mostra o botão *Cite this repository* |

**Código novo ou alterado:** além dos itens acima, a verificação confere cada mudança. Função, classe ou arquivo
**novo ou mexido** sem explicação (docstring em Python, Doxygen em C/C++) e erro grave apontado pelo cppcheck **na
linha nova** impedem de juntar. O código antigo que ninguém tocou só é medido: ninguém precisa documentar o projeto
inteiro de uma vez para fazer uma correção.

**Itens "Herdado":** o LARA já fornece esses arquivos para todos os repositórios, pela pasta `.github` da organização.
O repositório só precisa do seu se quiser algo diferente.

Versão 2 — dezembro de 2026. Elaborada a partir da proposta da equipe do TCC de Engenharia de Software (UnB).
