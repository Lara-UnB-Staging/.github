# 📘 Política dos repositórios do LARA

## Para que serve

No LARA, os projetos atravessam gerações de alunos. Quem sai leva consigo o que não ficou escrito. Esta política
garante que cada repositório deixe o necessário para **outra pessoa entender, rodar e continuar** o trabalho, e que o
laboratório guarde a própria história.

## Pensada para quem não é de software

A maioria das pessoas do LARA vem da engenharia elétrica, eletrônica, mecatrônica, biomédica e áreas próximas.
Por isso a política segue quatro princípios:

1. **Pouco obrigatório.** Só é obrigatório o que, se faltar, impede outra pessoa de usar o projeto. O resto é
   recomendado.
2. **Tudo tem modelo pronto.** Nenhuma regra pede para começar do zero: o [repositório modelo](https://github.com/Lara-UnB-Staging/modelo-repositorio)
   já vem cumprindo a política.
3. **A máquina confere, e explica.** A verificação automática diz em português o que falta e como resolver, em vez de
   só reprovar.
4. **Cada regra tem um porquê.** Se uma regra não resolve um problema real do laboratório, ela sai.

## As regras

| # | Regra | Nível | Por quê | Como aplicamos | Como medimos |
|---|---|---|---|---|---|
| R1 | **README** com o que é, como instalar e como rodar | Obrigatório | Sem ele, o próximo aluno perde semanas tentando rodar o projeto | Modelo de README; verificação automática | Itens 1 e 2 do checklist |
| R2 | **Licença** explícita | Obrigatório | Sem licença, ninguém pode reutilizar o código legalmente, nem o próprio laboratório em outro projeto | Modelo já com `LICENSE` | Item 4; *License* do Scorecard |
| R3 | **Descrição** e *topics* | Descrição obrigatória | Repositório sem descrição não é encontrado | Verificação automática | Item 5 |
| R4 | **Nome** em minúsculas, com hífen e prefixo por tipo | Recomendado em repositórios antigos; obrigatório nos novos | Hoje os nomes seguem quatro estilos diferentes e o tipo do repositório não aparece | Tabela de prefixos na página da organização | % de nomes no padrão |
| R5 | **Nada de segredos** e `.gitignore` adequado | Obrigatório | Senha publicada é senha vazada; arquivos de build poluem o histórico | Modelo com `.gitignore`; verificação automática | Itens 6 e 7 |
| R6 | **Mudanças por *pull request*** na *branch* principal | Recomendado | Uma segunda pessoa olhando evita erro e espalha o conhecimento | Proteção básica em todos (ninguém apaga nem reescreve a `main`); *pull request* obrigatório nos repositórios de equipe (`MANUTENCAO.md`); modelo de PR | *Code-Review* e *Branch-Protection* do Scorecard |
| R7 | **Mensagens de *commit*** claras, no padrão `tipo: o que mudou` | Recomendado | O histórico vira o diário do projeto | Exemplos no guia de contribuição | % de *commits* no padrão |
| R8 | **Versões e registro de mudanças** (`CHANGELOG.md`) | Recomendado | Mostra o que funcionava em cada momento, por exemplo na data de uma defesa ou de um artigo | Modelo com `CHANGELOG.md` | *Releases* e *changelog* presentes |
| R9 | **Verificação automática** ligada | Obrigatório nos novos | Confere as regras sem depender da memória de ninguém | *Workflow* pronto **Qualidade LARA** | Item 12; *CI-Tests* do Scorecard |
| R10 | **Responsável e ciclo de vida**: ativo, concluído ou arquivado | Recomendado | Hoje não se sabe o que está vivo; projeto concluído deve ser arquivado, não abandonado | Campo "Responsável" no README; arquivamento anual | % de inativos arquivados |
| R11 | **Código explicado**: cada arquivo e função com um comentário curto do que faz (docstring em Python, Doxygen em C/C++) | Recomendado | Quem continua o projeto não pode perguntar a quem saiu; hoje a mediana dos repositórios do LARA é de 6% das funções Python e 0% das C/C++ explicadas | Exemplos no guia de contribuição; modelo já comentado | % de arquivos e funções documentados (meta: 80%, o padrão da ferramenta *interrogate*) |

## O que acontece no dia a dia

```
você abre um pull request
        │
        ▼
verificação automática do LARA
        │
   ┌────┴─────────────┐
   ▼                  ▼
✅ tudo certo      ❌ falta algo obrigatório
pode juntar        a mensagem diz o quê e como resolver
```

## Como medimos a organização

Além do checklist, o laboratório acompanha indicadores públicos e reconhecidos:

- **[OpenSSF Scorecard](https://scorecard.dev)** — nota de 0 a 10 para as práticas de cada repositório (revisão,
  proteção da *branch*, CI, licença, manutenção).
- **Padrões de comunidade do GitHub** — presença dos arquivos de README, licença, contribuição e conduta.
- **Qualidade do código** — Flake8 e pylint para Python, cppcheck para C/C++, e a porcentagem de código
  explicado (R11).

## Manutenção

O que o sistema usa e pode vencer está em `validades.yml`, com data, fonte e plano B. Um robô confere essa lista todo
mês e abre uma *issue* quando algo pede ação. O passo a passo está em [MANUTENCAO.md](MANUTENCAO.md).

## Revisão

A política é revista uma vez por semestre, com quem estiver no laboratório. Sugestões: abra uma *issue* no
repositório `.github` da organização.

Versão 1 — dezembro de 2026.
