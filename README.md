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
| `ferramentas/` | Os scripts usados pelas verificações; também rodam no computador |

## Rodar a verificação no seu computador

```bash
pip install flake8 pylint
python ferramentas/checklist.py caminho/do/projeto --repo organizacao/projeto
python ferramentas/qualidade_codigo.py caminho/do/projeto
```

## Versões das ações usadas

As ações são fixadas pelo *hash* do *commit*, prática recomendada pelo OpenSSF Scorecard.

| Ação | Versão |
|---|---|
| `actions/checkout` | v7.0.1 |
| `actions/setup-python` | v7.1.0 |
| `actions/upload-artifact` | v7.0.2 |
| `ossf/scorecard-action` | v2.6.0 |
| `github/codeql-action/upload-sarif` | v4 |
