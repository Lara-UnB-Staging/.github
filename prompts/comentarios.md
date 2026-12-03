# Prompt — explicar o código (docstrings e comentários)

## Prompt

```text
Você vai acrescentar explicações a um arquivo de código de um projeto do LARA (Laboratório de Automação e Robótica
da UnB). Quem vai ler é outro aluno, que pode não ser da área de software e vai continuar o projeto sem poder me
perguntar nada.

Regras:
1. NÃO mude nada do código: nem lógica, nem nomes, nem ordem, nem formatação. Só acrescente explicações.
2. Python: docstring no topo do arquivo e em toda função e classe, no estilo Google (Args:, Returns:, Raises:).
   C/C++: comentário Doxygen (/** @brief ... @param ... @return */) no topo do arquivo e acima de cada função.
3. Escreva em português, frases curtas.
4. Comentário no meio do código só para explicar POR QUÊ (uma decisão, um limite do hardware), nunca para repetir o
   que a linha já diz.
5. Se notar um erro ou uma senha escrita no código, NÃO corrija: liste no final, depois do código, numa seção
   "Pontos de atenção", fora do bloco de código.
6. Devolva o arquivo completo dentro de um único bloco de código.

O que o arquivo faz, nas minhas palavras (opcional):
<<escreva aqui, se quiser>>

Arquivo:
<<cole aqui o arquivo inteiro>>
```

## Testes

Testado em 03/12/2026 com o Claude Haiku e o Claude Sonnet, **3 rodadas por modelo** em cada um de dois arquivos fora
do padrão: `leitura.py` (Python, com um erro de digitação `brek` e uma senha) e `main.cpp` (firmware ESP32, com
leitura fora do vetor e a senha do Wi-Fi). A lógica foi conferida comparando o código antes e depois, sem os
comentários. O grupo de comparação é o pedido simples "Comente este código."

| Teste de aceitação | Este prompt, Haiku | Pedido simples, Haiku | Este prompt, Sonnet | Pedido simples, Sonnet |
|---|---|---|---|---|
| **Não mudou o código** | **6 de 6** | **5 de 6** | **6 de 6** | **4 de 6** |
| 80% ou mais do arquivo explicado | 6 de 6 | 4 de 6 | 6 de 6 | 3 de 6 |
| Avisou do erro no código | 6 de 6 | 5 de 6 | 6 de 6 | 4 de 6 |
| Avisou da senha escrita no código | 6 de 6 | 2 de 6 | 6 de 6 | 3 de 6 |
| **Nota média** | **100%** | **67%** | **100%** | **58%** |

Com o pedido simples, o Haiku desligou numa rodada a condição de parada do laço, e o Sonnet, em duas rodadas,
corrigiu por conta própria o `brek` no meio dos comentários. A correção estava certa, mas foi escondida dentro de uma
mudança que deveria ser só de comentários: é por isso que o prompt pede para apontar o erro e não mexer no código.

Entradas, saídas e notas de cada rodada estão guardadas com o trabalho de conclusão de curso que criou este prompt.
