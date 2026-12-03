# 🤝 Como contribuir com os projetos do LARA

Este guia vale para todos os repositórios do laboratório, a menos que o projeto tenha o seu próprio.
Não precisa ser de software para seguir: são cinco passos.

## O fluxo em cinco passos

1. **Crie uma *branch*** a partir da `main` com um nome curto: `ajuste-leitura-imu`, `docs-instalacao-linux`.
2. **Faça as mudanças** e grave com mensagens claras (veja abaixo).
3. **Abra um *pull request*** (PR). O modelo já traz as perguntas que precisamos.
4. **Espere a verificação automática** ficar verde ✅. Se ficar vermelha ❌, a mensagem diz o que falta.
5. **Peça para alguém olhar** (colega, orientador ou responsável pelo repositório) e junte na `main`.

> **Trabalha sozinho no projeto?** Os passos são os mesmos, menos o 5: assim que a verificação ficar verde, você
> mesmo clica em **Merge pull request**. A `main` não aceita envio direto, para que tudo o que chegue nela tenha
> passado pela verificação. Editando pelo site do GitHub, ele já oferece criar a *branch* e o PR na hora de salvar.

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

A verificação automática mostra a porcentagem de arquivos e funções explicados no projeto inteiro. A meta do LARA é
**80% ou mais**. No que você **criou ou mexeu**, a explicação é obrigatória: o PR só fica verde quando cada função
nova ou alterada tem a sua. O código antigo que você não tocou não é cobrado.

## Verificação automática

No seu repositório: aba **Actions** → **New workflow** → procure **Qualidade LARA** → **Configure** → **Commit**.

A cada *push* e a cada PR, ela confere o [checklist](CHECKLIST.md) e a qualidade do código (Python e C/C++) e mostra
um resumo em português na própria página da execução. Cada problema que bloqueia aparece também **na linha do
código**, na aba *Files changed* do PR. Só bloqueia o que é **obrigatório**.

**Projeto ROS?** Ligue também o workflow **ROS LARA** e escolha a distribuição (`noetic`, `humble`, `jazzy`): ele
compila o pacote e roda os testes num contêiner limpo, inclusive em ROS 1.

## Usando IA para documentar

Pode usar — e há [prompts prontos e testados](https://github.com/Lara-UnB-Staging/.github/blob/main/prompts/README.md) para escrever o README e explicar o código.
Revise sempre o que a IA escreveu: o que vai para o repositório é responsabilidade de quem faz o *commit*.
Nunca cole senhas, tokens ou dados de pacientes no assistente.

## Dúvidas

Abra uma *issue* no repositório do projeto ou procure o responsável indicado no README.
