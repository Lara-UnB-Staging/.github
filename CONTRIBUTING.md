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

## Como comentar o código

Quem vai continuar o seu projeto não vai poder perguntar a você. Por isso, **todo arquivo e toda função levam uma
explicação curta**, escrita para alguém que nunca viu o projeto.

**Python** — *docstring* logo abaixo do `def`, no estilo Google ([PEP 257](https://peps.python.org/pep-0257/);
[Google Python Style Guide, 3.8](https://google.github.io/styleguide/pyguide.html#38-comments-and-docstrings)):

```python
def ler_angulo(porta, eixo="x"):
    """Lê o ângulo de um eixo da IMU.

    Args:
        porta: Porta serial já aberta.
        eixo: "x", "y" ou "z".

    Returns:
        Ângulo em graus, de -180 a 180.
    """
```

**C/C++ (firmware)** — comentário [Doxygen](https://www.doxygen.nl/manual/docblocks.html) acima de cada função:

```cpp
/**
 * @brief Lê o ângulo de um eixo da IMU.
 * @param eixo 0 = x, 1 = y, 2 = z.
 * @return Ângulo em graus, de -180 a 180.
 */
float lerAngulo(int eixo);
```

**Comentário no meio do código** só para dizer **por quê** — uma decisão, um limite do hardware, um valor tirado do
*datasheet*. Não repita o que o código já diz:

```python
time.sleep(0.01)  # o sensor envia a 100 Hz; esperar menos só gasta CPU
```

A verificação automática mostra a porcentagem de arquivos e funções explicados. A meta do LARA é **80% ou mais**.

## Verificação automática

No seu repositório: aba **Actions** → **New workflow** → procure **Qualidade LARA** → **Configure** → **Commit**.

A cada *push* e a cada PR, ela confere o [checklist](CHECKLIST.md) e a qualidade do código (Python e C/C++) e mostra
um resumo em português na própria página da execução. Só bloqueia o que é **obrigatório**.

## Usando IA para documentar

Pode usar — e há [prompts prontos e testados](https://github.com/Lara-UnB-Staging/.github/blob/main/prompts/README.md) para escrever o README e explicar o código.
Revise sempre o que a IA escreveu: o que vai para o repositório é responsabilidade de quem faz o *commit*.
Nunca cole senhas, tokens ou dados de pacientes no assistente.

## Dúvidas

Abra uma *issue* no repositório do projeto ou procure o responsável indicado no README.
