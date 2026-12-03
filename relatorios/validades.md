Conferência de 03/12/2026. Passo a passo em [MANUTENCAO.md](https://github.com/Lara-UnB-Staging/.github/blob/main/MANUTENCAO.md).

## Pede ação

- [ ] **ROS 1 Noetic (última versão do ROS 1)** (laboratório, bloqueia: não): vencido há 551 dias. Já perdeu o suporte. Projeto ativo: migrar para ROS 2. Projeto concluído: registrar no README o ambiente em que funciona (Ubuntu 20.04 + Noetic) e, se possível, um Dockerfile que recria esse ambiente; depois arquivar.
- [ ] **Python 2** (laboratório, bloqueia: não): vencido há 2528 dias. Já perdeu o suporte. Projeto ativo: converter para Python 3. Projeto concluído: registrar o ambiente no README e arquivar.
- [ ] **Python 3.10 (padrão do Ubuntu 22.04 e do ROS 2 Humble)** (laboratório, bloqueia: não): vencido há 63 dias. Já perdeu o suporte. Vai junto com a migração para Ubuntu 24.04 e ROS 2 Jazzy, que usam Python 3.12.
- [ ] **Proteção da branch principal** (sistema, bloqueia: não): 1 repositório(s) em que o código entra na main sem passar pela verificação (falta ligar a Qualidade LARA): medicao-linha-de-base. Um administrador roda: python ferramentas/protecao.py Lara-UnB-Staging --simular e depois sem --simular.

## Todos os itens

| Item | Tipo | Vence | Revisar | Situação |
|---|---|---|---|---|
| Python 3.12 | sistema | 31/10/2028 | — | em dia |
| Máquina do GitHub Actions (ubuntu-latest) | sistema | — | 01/04/2027 | em dia |
| Ações do GitHub (checkout, setup-python, upload-artifact, codeql, scorecard) | sistema | — | 01/06/2027 | em dia |
| pylint, flake8 e cppcheck | sistema | — | 01/06/2027 | em dia |
| Qlty (manutenibilidade) | sistema | — | 01/06/2027 | em dia |
| OpenSSF Scorecard | sistema | — | 01/06/2027 | em dia |
| endoflife.date (fonte das datas deste arquivo) | sistema | — | 01/06/2027 | em dia |
| Material for MkDocs (site de documentação) | sistema | 05/05/2027 | — | em dia |
| Plano gratuito do GitHub para organizações | sistema | — | 01/06/2027 | em dia |
| Donos da organização | sistema | — | 01/03/2027 | em dia |
| Senhas e tokens da automação | sistema | — | 01/03/2027 | em dia |
| Prompts de documentação testados | sistema | — | 03/06/2027 | em dia |
| ROS 1 Noetic (última versão do ROS 1) | laboratório | 31/05/2025 | — | vencido há 551 dias |
| ROS 2 Humble | laboratório | 31/05/2027 | — | em dia |
| Python 2 | laboratório | 01/01/2020 | — | vencido há 2528 dias |
| Python 3.10 (padrão do Ubuntu 22.04 e do ROS 2 Humble) | laboratório | 01/10/2026 | — | vencido há 63 dias |
| Repositório sentinela (Lara-UnB-Staging/modelo-repositorio) | sistema | — | — | em dia |
| Proteção da branch principal | sistema | — | — | 1 repositório(s) em que o código entra na main sem passar pela verificação (falta ligar a Qualidade LARA): medicao-linha-de-base |
