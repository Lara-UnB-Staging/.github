# 🔧 Manutenção do sistema de repositórios

Este documento é para quem cuida da organização do LARA no GitHub. Ele diz o que o sistema usa, o que vence, o que
roda sozinho e o que fazer quando alguma peça sai do ar. Foi escrito para que qualquer pessoa do laboratório consiga
manter tudo funcionando sem precisar falar com quem montou.

## A ideia: nada de fora pode travar o laboratório

- **Só bloqueia o que é nosso.** O que impede alguém de juntar código são o checklist (`ferramentas/checklist.py`,
  código do próprio LARA) e os erros que fazem o Python parar de rodar. Ferramentas de empresas, como o Qlty e o
  Scorecard, só informam: se saírem do ar, nenhum aluno fica travado.
- **Tudo é texto simples.** Política, modelos, checklist e ferramentas são Markdown, YAML e Python guardados em git.
  Se um dia o laboratório precisar sair do GitHub, o histórico inteiro vai junto para outro serviço.
- **Há cópia fora do GitHub.** O [Software Heritage](https://www.softwareheritage.org), arquivo público criado pelo Inria
  em parceria com a UNESCO, guarda cópias dos repositórios públicos do GitHub. Para garantir uma cópia atual de um projeto
  importante (por exemplo, no fim de um TCC), use o *Save Code Now* do site com o endereço do repositório. Projetos
  com *release* no [Zenodo](https://zenodo.org) também ficam com uma cópia e um DOI.
- **Tudo o que vence está anotado.** Cada peça de fora tem data de validade, fonte oficial e plano B no arquivo
  [`validades.yml`](validades.yml). Um robô confere essa lista todo mês.

## Quem cuida

| Papel | Quem | O que faz |
|---|---|---|
| Responsável pela organização | professor do laboratório | é dono da organização e decide as regras |
| Cuidador do sistema | um aluno, trocado a cada semestre | lê a issue mensal de validades e faz as renovações |

A organização deve ter **sempre pelo menos dois donos**, e um deles precisa ser professor. Aluno que se forma deixa
de ser dono no mesmo dia em que sai.

## O que roda sozinho

| Robô | Quando | O que faz | Onde ver |
|---|---|---|---|
| Conferir validades | todo dia 1º | lê o `validades.yml`, confere as datas na fonte, vê se as páginas de referência ainda abrem, confere o repositório sentinela e a proteção da branch principal. Abre ou atualiza **uma única issue** com o que pede ação e grava o relatório em [`relatorios/validades.md`](relatorios/validades.md) | issues com o rótulo `manutencao` |
| Repositório sentinela | todo dia 2 | o `modelo-repositorio` roda a verificação completa mesmo sem mudança nenhuma. Se algo de fora quebrou (uma ação do GitHub, o pylint, o Qlty), ele falha antes de algum aluno topar com o problema | aba Actions do `modelo-repositorio` |
| Dependabot | uma vez por mês | abre um pull request quando sai versão nova de uma ação do GitHub ou de uma biblioteca do modelo | pull requests do `.github` e do modelo |
| Página da organização | toda segunda | atualiza a tabela de repositórios | página inicial da organização |

O GitHub desliga os agendamentos de um repositório público que passa 60 dias sem atividade, sem avisar ninguém. O
robô de validades evita isso de dois jeitos: grava o relatório do mês no próprio repositório, o que conta como
atividade, e confere se o sentinela rodou nos últimos 40 dias.

## Quando a issue de validades abrir

1. Leia a lista **Pede ação**. Cada item diz o que aconteceu e o que fazer.
2. Item do tipo `sistema` que **bloqueia: sim** vem primeiro: ele pode travar alunos.
3. Se a data mudou na fonte, confira a página oficial e corrija a data no `validades.yml`.
4. Se uma peça saiu do ar, siga o plano B escrito no próprio item.
5. Faça a mudança por pull request no `.github`. A issue é atualizada no mês seguinte e se fecha sozinha quando
   nada mais pedir ação.
6. Item que o laboratório decidiu aceitar, como um projeto antigo em ROS 1 que já foi concluído, recebe o campo
   `ciente_ate` com uma data. Até lá, ele não volta a ser cobrado.

## Revisão de cada semestre

No começo de cada semestre letivo, o cuidador confere:

- [ ] os donos da organização (pelo menos dois, um professor)
- [ ] se algum workflow passou a usar senha ou token pessoal; se sim, anotar a data de expiração no `validades.yml`
- [ ] a proteção dos repositórios novos: `python ferramentas/protecao.py lara-unb --simular` e depois sem `--simular`
- [ ] os prompts de documentação: rodar de novo os testes com o modelo de IA que os alunos estiverem usando
- [ ] os repositórios sem mudança há mais de um ano: confirmar com o responsável e arquivar
- [ ] as datas de `revisar` que passaram: conferir a fonte e marcar a próxima revisão

## Como acrescentar um item

Toda vez que o sistema passar a depender de algo novo (uma ferramenta, um serviço, um token), acrescente um item no
`validades.yml`:

```yaml
- nome: Nome da ferramenta
  tipo: sistema
  onde: "arquivo em que ela aparece"
  vence: 2028-01-31
  fonte: https://pagina-oficial-que-mostra-a-data
  se_parar: "O que acontece se ela sair do ar e o que fazer."
  bloqueia: não
```

Sem data anunciada, troque `vence` por `revisar` com a data da próxima conferência. Se o produto estiver no
[endoflife.date](https://endoflife.date), acrescente `endoflife: produto/versão` e o robô confere a data sozinho.

## Proteção da branch principal

A ferramenta [`ferramentas/protecao.py`](ferramentas/protecao.py) cria a regra **Padrão LARA** em cada repositório.
No plano gratuito do GitHub não existe regra única para a organização inteira, por isso ela é aplicada repositório
por repositório e precisa ser rodada de novo quando surgem repositórios novos.

| Nível | Em quais repositórios | O que muda para o aluno |
|---|---|---|
| **Mínimo** | o `.github` e os que ainda não ligaram a verificação | ninguém apaga a `main` nem reescreve o histórico dela |
| **Básico** | todos os que têm a verificação Qualidade LARA | nada entra na `main` sem *pull request* e sem a verificação verde (README, licença, nada de segredo, código novo explicado e sem erro grave). **Não precisa de aprovação**: quem trabalha sozinho junta o próprio PR |
| **Equipe** | os que têm o *topic* `lara-equipe` | o básico, mais uma aprovação de outra pessoa |

O nível básico é o que garante que o repositório melhora a cada mudança: o que já existia não é cobrado, mas tudo o
que entra passa pelos critérios. O robô mensal lista os repositórios em que o código ainda entra sem passar pela
verificação.

O próprio `.github` fica no nível mínimo: os robôs da página da organização e do relatório de validades gravam
direto na `main`, e o GitHub não permite liberar só esses robôs. Mudanças feitas por pessoas no `.github` devem
passar por pull request, por combinado.

Os administradores da organização podem passar por cima da regra em emergência, por exemplo para apagar do
histórico uma senha publicada por engano.

**Por que a aprovação não vale para todos:** em 03/12/2026, 11 dos 18 repositórios do LARA com mudanças nos
últimos dois anos tinham um autor só. Exigir aprovação de outra pessoa travaria esses alunos, que não têm a quem
pedir. Quando um projeto passa a ter duas pessoas ou mais, acrescente o *topic* `lara-equipe` e rode a ferramenta.

## Validade dos projetos do laboratório

Os projetos também envelhecem. Em 03/12/2026, 28 dos 81 repositórios do LARA usavam ROS 1, que perdeu o suporte em
maio de 2025, e 16 tinham código em Python 2, sem suporte desde 2020.

**Usar ROS 1 ou Python 2 é permitido** quando o estudo exige (um driver, um equipamento ou um trabalho anterior que
só existe nessa versão). O projeto legado segue as mesmas regras dos outros: documentação, código novo explicado,
verificação automática e, se for ROS, o workflow **ROS LARA** com `ros-distro: noetic`. A diferença é que precisa
dizer **em que ambiente funciona e por quê** (item 15 do checklist, obrigatório nesse caso). O repositório
[`exemplo-ros1`](https://github.com/Lara-UnB-Staging/exemplo-ros1) mostra como fica. Por isso o README modelo tem a seção **Ambiente testado** (sistema
operacional, versão do ROS, do Python e data do último teste). Com ela, quem pegar o projeto daqui a cinco anos sabe
o que instalar, ou monta um contêiner com aquele ambiente.
