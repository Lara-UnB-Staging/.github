"""Gera a página inicial da organização (``profile/README.md``).

Lê o modelo ``modelos/perfil.md`` e troca ``{{ORG}}`` pelo nome da organização e
``{{REPOSITORIOS}}`` pela tabela de repositórios públicos, com o selo de qualidade
de quem já ligou a verificação. Roda toda segunda-feira pelo ``perfil.yml``.

Uso::

    python gerar_perfil.py lara-unb
"""

import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

TIPOS = {"projeto-": "🔬 projeto", "pacote-": "📦 pacote", "tutorial-": "📖 tutorial", "trabalho-": "🎓 trabalho",
         "artigo-": "📄 artigo"}
ATIVO_DIAS = 365


def api(caminho, token):
    """Faz uma consulta GET na API do GitHub.

    Args:
        caminho: Parte da URL depois de ``https://api.github.com/``.
        token: Token de acesso; vazio faz a consulta sem autenticação.

    Returns:
        A resposta já convertida de JSON, ou ``None`` se a consulta falhar.
    """
    req = urllib.request.Request(f"https://api.github.com/{caminho}",
                                 headers={"Accept": "application/vnd.github+json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except (OSError, ValueError):
        return None


def repositorios(org, token):
    """Lista todos os repositórios públicos da organização, página por página.

    Args:
        org: Nome da organização no GitHub.
        token: Token de acesso à API.

    Returns:
        Lista com os dados de cada repositório, como a API devolve.
    """
    todos, pagina = [], 1
    while True:
        lote = api(f"orgs/{org}/repos?type=public&per_page=100&page={pagina}", token) or []
        todos += lote
        if len(lote) < 100:
            return todos
        pagina += 1


def tipo(nome):
    """Diz o tipo do repositório pelo prefixo do nome (``projeto-``, ``pacote-``...).

    Args:
        nome: Nome do repositório.

    Returns:
        Rótulo com emoji, ou ``—`` se o nome não seguir a convenção.
    """
    for prefixo, rotulo in TIPOS.items():
        if nome.startswith(prefixo):
            return rotulo
    return "—"


def linha(org, r, token):
    """Monta a linha da tabela de um repositório.

    Args:
        org: Nome da organização.
        r: Dados do repositório devolvidos pela API.
        token: Token de acesso à API.

    Returns:
        Linha em Markdown com nome, descrição, tipo, selo de qualidade e data.
    """
    nome = r["name"]
    tem_ci = api(f"repos/{org}/{nome}/contents/.github/workflows/qualidade.yml", token) is not None
    selo = (f"[![Qualidade](https://github.com/{org}/{nome}/actions/workflows/qualidade.yml/badge.svg)]"
            f"(https://github.com/{org}/{nome}/actions/workflows/qualidade.yml)") if tem_ci else "—"
    descricao = (r.get("description") or "_sem descrição_").replace("|", "/").strip()
    if len(descricao) > 110:
        descricao = descricao[:107].rsplit(" ", 1)[0] + "…"
    data = r["pushed_at"][:10]
    return f"| [{nome}](https://github.com/{org}/{nome}) | {descricao} | {tipo(nome)} | {selo} | {data} |"


def tabela(org, token):
    """Monta a tabela de repositórios: os ativos à mostra e os outros recolhidos.

    Ativo é o repositório não arquivado com mudança nos últimos ``ATIVO_DIAS`` dias.

    Args:
        org: Nome da organização.
        token: Token de acesso à API.

    Returns:
        Texto em Markdown com o resumo, a tabela dos ativos e, recolhida, a dos outros.
    """
    agora = datetime.now(timezone.utc)
    repos = [r for r in repositorios(org, token) if r["name"] != ".github" and not r.get("fork")]
    repos.sort(key=lambda r: r["pushed_at"], reverse=True)
    ativos = [r for r in repos if not r.get("archived") and
              (agora - datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00"))).days <= ATIVO_DIAS]
    outros = [r for r in repos if r not in ativos]
    cab = ["| Repositório | O que é | Tipo | Qualidade | Última mudança |", "|---|---|---|---|---|"]
    partes = [f"**{len(repos)} repositórios** · {len(ativos)} com mudanças no último ano · atualizado em "
              f"{agora:%d/%m/%Y}", ""]
    if ativos:
        partes += cab + [linha(org, r, token) for r in ativos]
    if outros:
        partes += ["", f"<details><summary>Ver os outros {len(outros)} repositórios (sem mudanças há mais de um ano "
                       f"ou arquivados)</summary>", ""]
        partes += cab + [linha(org, r, token) for r in outros] + ["", "</details>"]
    return "\n".join(partes)


def main():
    """Lê o modelo, preenche com a organização e a tabela e grava ``profile/README.md``."""
    org = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GITHUB_REPOSITORY_OWNER", "")
    raiz = Path(__file__).resolve().parent.parent
    token = os.environ.get("GITHUB_TOKEN", "")
    modelo = (raiz / "modelos" / "perfil.md").read_text(encoding="utf-8")
    texto = modelo.replace("{{ORG}}", org).replace("{{REPOSITORIOS}}", tabela(org, token))
    (raiz / "profile" / "README.md").write_text(texto, encoding="utf-8")
    print(f"profile/README.md gerado para {org}")


if __name__ == "__main__":
    main()
