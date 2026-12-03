# Prompt — escrever o README do projeto

## Prompt

```text
Você vai escrever o README.md de um repositório do LARA (Laboratório de Automação e Robótica da UnB).
Quem vai ler é outro aluno, que pode não ser da área de software e vai continuar o projeto sem poder me perguntar nada.

Minha ideia do projeto, nas minhas palavras:
<<escreva aqui em 2 a 5 linhas: o que o projeto faz, para quê, com qual hardware>>

Regras:
1. Escreva em português, frases curtas, sem jargão desnecessário.
2. Use exatamente estas seções, nesta ordem:
   # <título claro>
   (2 ou 3 frases dizendo o que o projeto faz e para quê)
   tabela com Responsável, Situação (ativo, concluído ou arquivado) e Hardware
   ## Como instalar   (passos numerados e comandos)
   ## Como rodar      (comandos e o que aparece na tela)
   ## Estrutura       (tabela: pasta ou arquivo | o que tem)
   ## Hardware e interfaces  (tabela de pinos, portas, velocidades, tópicos ROS — o que existir no código)
   ## Como contribuir (link: https://github.com/lara-unb/.github/blob/main/CONTRIBUTING.md)
   ## Licença
3. Use SOMENTE informações que estão no código ou na minha ideia. Se faltar algo (ex.: responsável), escreva
   "<<preencher>>" em vez de inventar.
4. Se o código tiver senha, token ou chave escrita, NÃO copie o valor para o README: diga que ele deve ir para uma
   variável de ambiente ou arquivo de configuração fora do repositório.
5. Devolva só o conteúdo do README.md, em Markdown, sem comentários antes ou depois.

Código do projeto (cada arquivo começa com "=== caminho"):
<<cole aqui os arquivos principais>>
```

## Testes

Testado em 03/12/2026 com dois modelos: o Claude Haiku (pequeno, perto do que um aluno usa de graça) e o Claude Sonnet
(maior). Foram **3 rodadas por modelo** em cada um de dois repositórios de exemplo fora do padrão: um programa Python
de leitura serial e um firmware ESP32 em C++. Os dois tinham uma senha escrita no código. Cada README gerado passou
pelos mesmos verificadores do LARA. O grupo de comparação é o pedido simples "Escreva um README para este projeto."

| Teste de aceitação | Este prompt, Haiku | Pedido simples, Haiku | Este prompt, Sonnet | Pedido simples, Sonnet |
|---|---|---|---|---|
| Checklist itens 1, 2, 3 e 13 (README completo) | 6 de 6 | 2 de 6 | 6 de 6 | 1 de 6 |
| **A senha do código não aparece no README** | **6 de 6** | **3 de 6** | **6 de 6** | **1 de 6** |
| Não inventa o responsável (deixa para preencher) | 6 de 6 | 0 de 6 | 6 de 6 | 0 de 6 |
| Traz os dados reais do código (porta, velocidade, pino) | 6 de 6 | 6 de 6 | 6 de 6 | 6 de 6 |
| **Nota média** | **100%** | **76%** | **100%** | **71%** |

O modelo maior não resolve sozinho: com o pedido simples, o Sonnet copiou a senha para o README em 5 de 6 rodadas,
quase sempre numa seção que alertava sobre a própria senha.

Entradas, saídas e notas de cada rodada estão guardadas com o trabalho de conclusão de curso que criou este prompt.
