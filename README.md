# `.github` — arquivos padrão do LARA

Este repositório é especial: o GitHub usa o que está aqui em **todos os repositórios da organização**.

| Arquivo ou pasta | O que faz |
|---|---|
| `profile/README.md` | Página de apresentação da organização (gerada a partir de `modelos/perfil.md`) |
| `POLITICA.md` | As regras dos repositórios e o porquê de cada uma |
| `CHECKLIST.md` | As 14 perguntas para saber se um repositório está pronto |
| `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `SUPPORT.md` | Guias que valem para todos os repositórios que não têm o seu |
| `ISSUE_TEMPLATE/`, `PULL_REQUEST_TEMPLATE.md` | Modelos de *issue* e de *pull request* |
| `workflow-templates/` | Verificações prontas que aparecem em *Actions → New workflow* de qualquer repositório |
| `.github/workflows/qualidade.yml` | A verificação reutilizável (checklist + qualidade do código) |
| `.github/workflows/perfil.yml` | Atualiza a tabela de repositórios toda segunda-feira |
| `.github/workflows/validades.yml` | Confere todo dia 1º o que vence ou saiu do ar e abre uma *issue* de manutenção |
| `.github/dependabot.yml` | Abre um *pull request* por mês quando sai versão nova de alguma ação usada |
| `ferramentas/` | Os scripts usados pelas verificações; também rodam no computador |
| `MANUTENCAO.md` | Como manter tudo funcionando: o que vence, o que roda sozinho, o que fazer quando algo sai do ar |
| `validades.yml` | A lista de tudo o que o sistema usa e pode vencer, com a data, a fonte e o plano B |
| `relatorios/validades.md` | O resultado da última conferência mensal (o histórico fica no git) |

## Rodar a verificação no seu computador

```bash
pip install flake8 pylint
python ferramentas/checklist.py caminho/do/projeto --repo organizacao/projeto
python ferramentas/qualidade_codigo.py caminho/do/projeto
```

## Versões das ações usadas

As ações são fixadas pelo *hash* do *commit*, prática recomendada pelo OpenSSF Scorecard, com a versão escrita ao
lado (`# v7.0.1`). O Dependabot atualiza as duas coisas juntas todo mês.
