"""Confere as validades do sistema de repositórios do LARA.

Lê o arquivo validades.yml e, para cada item, diz se está vencido, se vence em breve, se passou da data de
revisão, se a data mudou na fonte (endoflife.date) ou se a página da fonte saiu do ar. Escreve o relatório em
Markdown para a issue de manutenção e para o resumo da execução no GitHub Actions.

Uso:
    python ferramentas/validades.py validades.yml --relatorio relatorio.md
    python ferramentas/validades.py validades.yml --hoje 2027-05-01 --sem-rede
"""

import argparse
import datetime
import http.client
import json
import os
import sys
import urllib.error
import urllib.request

import yaml

import protecao

AVISO_DIAS = 120
TEMPO_LIMITE = 20
CABECALHO = {"User-Agent": "lara-validades/1.0"}


def baixar(url):
    """Busca uma URL e devolve o código HTTP e o corpo.

    Args:
        url: endereço a buscar.

    Returns:
        Tupla (código HTTP, corpo em texto). Em erro de rede, o código é 0 e o corpo traz a mensagem.
    """
    cabecalho = dict(CABECALHO)
    # Sem o token, a API do GitHub aceita só 60 consultas por hora vindas do mesmo endereço.
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        cabecalho["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    pedido = urllib.request.Request(url, headers=cabecalho)
    try:
        with urllib.request.urlopen(pedido, timeout=TEMPO_LIMITE) as resposta:
            return resposta.status, resposta.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as erro:
        return erro.code, ""
    except (urllib.error.URLError, OSError, http.client.HTTPException) as erro:
        return 0, str(erro)


def data(valor):
    """Converte o valor lido do YAML em data.

    Args:
        valor: data já convertida pelo YAML, texto AAAA-MM-DD ou vazio.

    Returns:
        Um datetime.date, ou None se o campo estiver vazio.
    """
    if not valor:
        return None
    if isinstance(valor, datetime.date):
        return valor
    return datetime.date.fromisoformat(str(valor))


def data_na_fonte(produto):
    """Consulta a data de fim de suporte no endoflife.date.

    Args:
        produto: texto no formato produto/versão, por exemplo python/3.12.

    Returns:
        Tupla (data ou None, mensagem de erro ou None). A API devolve False quando não há data anunciada.
    """
    codigo, corpo = baixar(f"https://endoflife.date/api/{produto}.json")
    if codigo != 200:
        return None, f"endoflife.date não respondeu ({codigo or corpo})"
    try:
        fim = json.loads(corpo).get("eol")
    except ValueError:
        return None, "endoflife.date devolveu uma resposta que não é JSON"
    if isinstance(fim, str):
        return datetime.date.fromisoformat(fim), None
    return None, None


def avaliar(item, hoje, com_rede):
    """Avalia um item da lista de validades.

    Args:
        item: dicionário lido do validades.yml.
        hoje: data de referência.
        com_rede: se False, não consulta a internet (útil para testar).

    Returns:
        Lista de avisos em texto. Lista vazia quando o item está em dia.
    """
    avisos = []
    vence = data(item.get("vence"))
    revisar = data(item.get("revisar"))
    ciente = data(item.get("ciente_ate"))
    # Item que o laboratório já decidiu aceitar não volta para a issue até a data combinada.
    if ciente and ciente >= hoje:
        return []
    if vence:
        dias = (vence - hoje).days
        if dias < 0:
            avisos.append(f"vencido há {-dias} dias")
        elif dias <= AVISO_DIAS:
            avisos.append(f"vence em {dias} dias")
    if revisar and revisar <= hoje:
        avisos.append(f"passou da data de revisão ({revisar:%d/%m/%Y})")
    if not com_rede:
        return avisos
    if item.get("endoflife"):
        na_fonte, erro = data_na_fonte(item["endoflife"])
        if erro:
            avisos.append(erro)
        elif na_fonte and vence and na_fonte != vence:
            avisos.append(f"a data mudou na fonte: lá está {na_fonte:%d/%m/%Y}, aqui está {vence:%d/%m/%Y}")
    if item.get("fonte"):
        codigo, _ = baixar(item["fonte"])
        if codigo == 0 or codigo >= 400:
            avisos.append(f"a página da fonte não abriu (código {codigo})")
    return avisos


def conferir_sentinela(repositorio, arquivo_workflow, hoje):
    """Confere se o workflow do repositório sentinela continua ligado, rodando e passando.

    O GitHub desliga os agendamentos de um repositório público depois de 60 dias sem atividade, sem avisar
    ninguém. Por isso esta conferência olha a situação do workflow e a data da última execução.

    Args:
        repositorio: dono/nome do repositório sentinela, por exemplo Lara-UnB-Staging/modelo-repositorio.
        arquivo_workflow: nome do arquivo do workflow, por exemplo qualidade.yml.
        hoje: data de referência.

    Returns:
        Lista de avisos em texto. Lista vazia quando o sentinela está saudável.
    """
    base = f"https://api.github.com/repos/{repositorio}/actions/workflows/{arquivo_workflow}"
    codigo, corpo = baixar(base)
    if codigo != 200:
        return [f"não consegui consultar o workflow ({codigo or corpo})"]
    estado = json.loads(corpo).get("state")
    if estado != "active":
        return [f"o workflow está desligado ({estado}); religar com: gh workflow enable {arquivo_workflow} "
                f"--repo {repositorio}"]
    codigo, corpo = baixar(f"{base}/runs?per_page=1&exclude_pull_requests=true")
    execucoes = json.loads(corpo).get("workflow_runs", []) if codigo == 200 else []
    if not execucoes:
        return ["nenhuma execução encontrada"]
    ultima = execucoes[0]
    dia = datetime.date.fromisoformat(ultima["created_at"][:10])
    avisos = []
    if (hoje - dia).days > 40:
        avisos.append(f"a última execução foi em {dia:%d/%m/%Y}, há mais de 40 dias")
    if ultima.get("conclusion") not in ("success", None):
        avisos.append(f"a última execução terminou com '{ultima['conclusion']}': {ultima['html_url']}")
    return avisos


def formatar_data(valor):
    """Escreve a data no formato brasileiro, ou um traço se não houver."""
    return f"{valor:%d/%m/%Y}" if valor else "—"


def relatorio(itens, resultados, hoje):
    """Monta o relatório em Markdown.

    Args:
        itens: lista de itens do validades.yml.
        resultados: lista de avisos de cada item, na mesma ordem.
        hoje: data de referência.

    Returns:
        Texto em Markdown com os itens que pedem ação primeiro e depois a tabela completa.
    """
    repositorio = os.environ.get("GITHUB_REPOSITORY", "Lara-UnB-Staging/.github")
    linhas = [f"Conferência de {hoje:%d/%m/%Y}. Passo a passo em "
              f"[MANUTENCAO.md](https://github.com/{repositorio}/blob/main/MANUTENCAO.md).", ""]
    pendentes = [(i, a) for i, a in zip(itens, resultados) if a]
    if pendentes:
        linhas += ["## Pede ação", ""]
        for item, avisos in pendentes:
            linhas.append(f"- [ ] **{item['nome']}** ({item.get('tipo', 'sistema')}, bloqueia: "
                          f"{item.get('bloqueia', 'não')}): {'; '.join(avisos)}. {item.get('se_parar', '')}")
        linhas.append("")
    else:
        linhas += ["Nada pede ação este mês.", ""]
    linhas += ["## Todos os itens", "", "| Item | Tipo | Vence | Revisar | Situação |", "|---|---|---|---|---|"]
    for item, avisos in zip(itens, resultados):
        ciente = data(item.get("ciente_ate"))
        if avisos:
            situacao = "; ".join(avisos)
        elif ciente and ciente >= hoje:
            situacao = f"vencido, laboratório ciente até {ciente:%d/%m/%Y}"
        else:
            situacao = "em dia"
        linhas.append(f"| {item['nome']} | {item.get('tipo', 'sistema')} | {formatar_data(data(item.get('vence')))} "
                      f"| {formatar_data(data(item.get('revisar')))} | {situacao} |")
    return "\n".join(linhas) + "\n"


def main():
    """Lê os argumentos, avalia todos os itens e grava o relatório."""
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("arquivo", help="caminho do validades.yml")
    parser.add_argument("--relatorio", help="onde gravar o relatório em Markdown")
    parser.add_argument("--hoje", help="data de referência AAAA-MM-DD (padrão: hoje)")
    parser.add_argument("--sem-rede", action="store_true", help="não consultar a internet")
    parser.add_argument("--sentinela", help="repositório sentinela e workflow, no formato dono/nome:arquivo.yml")
    parser.add_argument("--protecao", help="organização em que conferir a proteção da branch principal")
    args = parser.parse_args()

    hoje = datetime.date.fromisoformat(args.hoje) if args.hoje else datetime.date.today()
    with open(args.arquivo, encoding="utf-8") as arquivo:
        itens = yaml.safe_load(arquivo)
    resultados = [avaliar(item, hoje, not args.sem_rede) for item in itens]
    if args.sentinela and not args.sem_rede:
        repositorio, arquivo_workflow = args.sentinela.split(":")
        itens.append({"nome": f"Repositório sentinela ({repositorio})", "tipo": "sistema", "bloqueia": "sim",
                      "se_parar": "Abrir a última execução, ver qual passo falhou e corrigir no .github. "
                                  "Detalhes em MANUTENCAO.md."})
        resultados.append(conferir_sentinela(repositorio, arquivo_workflow, hoje))
    if args.protecao and not args.sem_rede:
        sem_protecao, sem_criterios = protecao.conferir(args.protecao)
        itens.append({"nome": "Proteção da branch principal", "tipo": "sistema", "bloqueia": "não",
                      "se_parar": "Um administrador roda: python ferramentas/protecao.py "
                                  f"{args.protecao} --simular e depois sem --simular."})
        avisos = []
        if sem_protecao:
            avisos.append(f"{len(sem_protecao)} repositório(s) sem proteção: {', '.join(sem_protecao)}")
        if sem_criterios:
            avisos.append(f"{len(sem_criterios)} repositório(s) em que o código entra na main sem passar pela "
                          f"verificação (falta ligar a Qualidade LARA): {', '.join(sem_criterios)}")
        resultados.append(avisos)
    texto = relatorio(itens, resultados, hoje)
    pendentes = sum(1 for avisos in resultados if avisos)

    print(texto)
    if args.relatorio:
        with open(args.relatorio, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)
    # O GitHub Actions lê estes dois arquivos para mostrar o resumo e decidir se abre a issue.
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as arquivo:
            arquivo.write(texto)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as arquivo:
            arquivo.write(f"pendentes={pendentes}\n")


if __name__ == "__main__":
    main()
