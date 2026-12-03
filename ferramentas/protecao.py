"""Aplica e confere a proteção padrão do LARA na branch principal de cada repositório.

No plano gratuito do GitHub não existe regra única para a organização inteira, então esta ferramenta cria a
mesma regra ("Padrão LARA") em cada repositório. São três níveis:

    mínimo   só o repositório .github e os que ainda não têm a verificação automática: ninguém apaga a
             branch principal nem reescreve o histórico dela (force push).
    básico   todos os repositórios com a verificação automática: além do mínimo, mudança só entra na main
             por pull request e com a verificação passando (README, licença, nada de segredo, código novo
             explicado e sem erro grave). Não precisa de aprovação de outra pessoa: quem trabalha sozinho abre
             o pull request e junta ele mesmo assim que a verificação fica verde.
    equipe   repositórios com o topic lara-equipe: além do básico, uma aprovação de outra pessoa.

Os administradores da organização podem passar por cima da regra em emergência, por exemplo para apagar do
histórico uma senha publicada por engano.

Uso (precisa de um token de administrador da organização em GITHUB_TOKEN):
    python ferramentas/protecao.py Lara-UnB-Staging --simular
    python ferramentas/protecao.py Lara-UnB-Staging
    python ferramentas/protecao.py Lara-UnB-Staging --conferir
"""

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request

NOME_DA_REGRA = "Padrão LARA"
TOPIC_EQUIPE = "lara-equipe"
VERIFICACOES = ["lara / Checklist do LARA", "lara / Qualidade do código"]


def api(metodo, caminho, corpo=None):
    """Chama a API REST do GitHub.

    Args:
        metodo: GET, POST, PUT ou DELETE.
        caminho: caminho depois de https://api.github.com, por exemplo /orgs/lara-unb/repos.
        corpo: dicionário enviado como JSON, ou None.

    Returns:
        Tupla (código HTTP, resposta já convertida de JSON, ou None quando não há corpo).
    """
    dados = json.dumps(corpo).encode("utf-8") if corpo is not None else None
    pedido = urllib.request.Request(f"https://api.github.com{caminho}", data=dados, method=metodo, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "lara-protecao/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
        **({"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"} if os.environ.get("GITHUB_TOKEN") else {}),
    })
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            texto = resposta.read().decode("utf-8")
            return resposta.status, json.loads(texto) if texto else None
    except urllib.error.HTTPError as erro:
        texto = erro.read().decode("utf-8", errors="replace")
        return erro.code, json.loads(texto) if texto.startswith("{") else texto


def listar_repositorios(organizacao):
    """Lista os repositórios da organização, de 100 em 100.

    Args:
        organizacao: nome da organização no GitHub.

    Returns:
        Lista de dicionários com os dados de cada repositório.
    """
    repositorios, pagina = [], 1
    while True:
        codigo, lote = api("GET", f"/orgs/{organizacao}/repos?per_page=100&type=all&page={pagina}")
        if codigo != 200 or not lote:
            return repositorios
        repositorios += lote
        pagina += 1


def tem_verificacao(organizacao, repositorio):
    """Diz se o repositório tem o workflow Qualidade LARA rodando em pull request.

    Exigir uma verificação que nunca roda deixaria todo pull request parado esperando por ela. No próprio
    repositório .github, o qualidade.yml é a versão reutilizável e não roda em pull request.
    """
    codigo, arquivo = api("GET", f"/repos/{organizacao}/{repositorio}/contents/.github/workflows/qualidade.yml")
    if codigo != 200:
        return False
    texto = base64.b64decode(arquivo.get("content", "")).decode("utf-8", errors="replace")
    return "pull_request" in texto


def montar_regra(nivel):
    """Monta o conteúdo da regra para a API de rulesets.

    Args:
        nivel: "mínimo", "básico" ou "equipe".

    Returns:
        Dicionário no formato da API de rulesets do GitHub.
    """
    regras = [{"type": "deletion"}, {"type": "non_fast_forward"}]
    liberados = [{"actor_id": 1, "actor_type": "OrganizationAdmin", "bypass_mode": "always"}]
    if nivel in ("básico", "equipe"):
        regras.append({"type": "pull_request", "parameters": {
            "required_approving_review_count": 1 if nivel == "equipe" else 0,
            "dismiss_stale_reviews_on_push": nivel == "equipe",
            "require_code_owner_review": False,
            "require_last_push_approval": False,
            "required_review_thread_resolution": False,
        }})
        regras.append({"type": "required_status_checks", "parameters": {
            "strict_required_status_checks_policy": False,
            "required_status_checks": [{"context": nome} for nome in VERIFICACOES],
        }})
    return {
        "name": NOME_DA_REGRA,
        "target": "branch",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
        "rules": regras,
        "bypass_actors": liberados,
    }


def nivel_de(repo, com_verificacao):
    """Escolhe o nível pelo topic do repositório e pela presença da verificação automática.

    O repositório .github fica sempre no nível mínimo: os robôs que atualizam a página da organização e o
    relatório de validades gravam direto na main, e o GitHub só aceita liberar o GitHub Actions de uma regra
    quando ele está instalado como aplicativo na organização. Repositório sem a verificação também fica no
    mínimo, porque exigir uma verificação que nunca roda travaria todo pull request.

    Args:
        repo: dados do repositório na API.
        com_verificacao: se o workflow Qualidade LARA roda em pull request nele.

    Returns:
        "mínimo", "básico" ou "equipe".
    """
    if repo["name"] == ".github" or not com_verificacao:
        return "mínimo"
    return "equipe" if TOPIC_EQUIPE in repo.get("topics", []) else "básico"


def aplicar(organizacao, repo, simular):
    """Cria ou atualiza a regra Padrão LARA em um repositório.

    Returns:
        Uma linha de texto com o que foi feito.
    """
    nome = repo["name"]
    nivel = nivel_de(repo, nome != ".github" and tem_verificacao(organizacao, nome))
    regra = montar_regra(nivel)
    extra = ""
    if nivel == "mínimo" and nome != ".github":
        extra = " (falta ligar a verificação Qualidade LARA; depois, rode esta ferramenta de novo)"
    _, existentes = api("GET", f"/repos/{organizacao}/{nome}/rulesets")
    atual = next((r for r in existentes or [] if isinstance(r, dict) and r.get("name") == NOME_DA_REGRA), None)
    if simular:
        return f"{nome}: {'atualizaria' if atual else 'criaria'} nível {nivel}{extra}"
    if atual:
        codigo, resposta = api("PUT", f"/repos/{organizacao}/{nome}/rulesets/{atual['id']}", regra)
    else:
        codigo, resposta = api("POST", f"/repos/{organizacao}/{nome}/rulesets", regra)
    if codigo not in (200, 201):
        return f"{nome}: ERRO {codigo} {resposta}"
    return f"{nome}: nível {nivel} {'atualizado' if atual else 'criado'}{extra}"


def conferir(organizacao):
    """Lista os repositórios ativos sem proteção e os que ainda não exigem a verificação para entrar na main.

    Só lê dados públicos, então funciona com o token comum do GitHub Actions.

    Returns:
        Par (sem_protecao, sem_criterios): nomes dos repositórios sem a proteção mínima e dos que têm a
        proteção mas deixam código entrar na main sem passar pela verificação automática.
    """
    sem_protecao, sem_criterios = [], []
    for repo in listar_repositorios(organizacao):
        if repo.get("archived") or repo.get("fork"):
            continue
        codigo, regras = api("GET", f"/repos/{organizacao}/{repo['name']}/rules/branches/{repo['default_branch']}")
        tipos = {r.get("type") for r in regras} if codigo == 200 and isinstance(regras, list) else set()
        if not {"deletion", "non_fast_forward"} <= tipos:
            sem_protecao.append(repo["name"])
        elif repo["name"] != ".github" and not {"pull_request", "required_status_checks"} <= tipos:
            sem_criterios.append(repo["name"])
    return sem_protecao, sem_criterios


def main():
    """Lê os argumentos e aplica, simula ou confere a proteção em todos os repositórios."""
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("organizacao")
    parser.add_argument("--simular", action="store_true", help="mostra o que faria, sem mudar nada")
    parser.add_argument("--conferir", action="store_true", help="lista os repositórios ainda sem proteção")
    parser.add_argument("--repositorio", help="aplica em um repositório só")
    args = parser.parse_args()

    if args.conferir:
        sem_protecao, sem_criterios = conferir(args.organizacao)
        print(f"{len(sem_protecao)} repositório(s) sem proteção: {', '.join(sem_protecao) or 'nenhum'}")
        print(f"{len(sem_criterios)} repositório(s) sem exigir a verificação: {', '.join(sem_criterios) or 'nenhum'}")
        return
    for repo in listar_repositorios(args.organizacao):
        # Repositório arquivado já é só leitura, e em fork a branch principal acompanha o projeto de origem.
        if repo.get("archived") or repo.get("fork"):
            continue
        if args.repositorio and repo["name"] != args.repositorio:
            continue
        print(aplicar(args.organizacao, repo, args.simular))


if __name__ == "__main__":
    main()
