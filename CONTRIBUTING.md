# 🤝 Como contribuir com os projetos do LARA

Este guia vale para todos os repositórios do laboratório, a menos que o projeto tenha o seu próprio.
Não precisa ser de software para seguir: são cinco passos.

## O fluxo em cinco passos

1. **Crie uma *branch*** a partir da `main` com um nome curto: `ajuste-leitura-imu`, `docs-instalacao-linux`.
2. **Faça as mudanças** e grave com mensagens claras (veja abaixo).
3. **Abra um *pull request*** (PR). O modelo já traz as perguntas que precisamos.
4. **Espere a verificação automática** ficar verde ✅. Se ficar vermelha ❌, a mensagem diz o que falta.
5. **Peça para alguém olhar** (colega, orientador ou responsável pelo repositório) e junte na `main`.

> Projeto só seu e pequeno? Tudo bem trabalhar direto na `main`, mas a verificação automática continua valendo.

## Mensagens de *commit*

Formato: `tipo: o que mudou`, no presente e em poucas palavras.

| Tipo | Quando usar | Exemplo |
|---|---|---|
| `feat` | algo novo | `feat: leitura do segundo sensor IMU` |
| `fix` | correção | `fix: taxa de amostragem estava em 50 Hz` |
| `docs` | só documentação | `docs: instalação no Linux` |
| `refactor` | reorganização sem mudar o comportamento | `refactor: separa filtro em função própria` |
| `chore` | manutenção, configuração | `chore: atualiza .gitignore` |

Padrão adotado: [Conventional Commits](https://www.conventionalcommits.org/pt-br/v1.0.0/).

## Versões

Quando o projeto chega a um ponto importante (uma defesa, um artigo, um experimento), crie uma *release* no GitHub
(`v1.0.0`) e anote no `CHANGELOG.md` o que mudou. Assim qualquer pessoa consegue voltar exatamente àquela versão.
Padrões: [SemVer](https://semver.org/lang/pt-BR/) e [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/).

## Verificação automática

No seu repositório: aba **Actions** → **New workflow** → procure **Qualidade LARA** → **Configure** → **Commit**.

A cada *push* e a cada PR, ela confere o [checklist](CHECKLIST.md) e a qualidade do código (Python e C/C++) e mostra
um resumo em português na própria página da execução. Só bloqueia o que é **obrigatório**.

## Usando IA para documentar

Pode usar. Revise sempre o que a IA escreveu: o que vai para o repositório é responsabilidade de quem faz o *commit*.
Nunca cole senhas, tokens ou dados de pacientes no assistente.

## Dúvidas

Abra uma *issue* no repositório do projeto ou procure o responsável indicado no README.
