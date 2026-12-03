import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

IGNORAR = {".git", ".lara-ferramentas", "node_modules", "build", "install", "log", "venv", ".venv", "__pycache__", "devel"}
MAX_BYTES = 1_000_000

SEGREDOS = [
    ("chave privada", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
    ("token do GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("chave da AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("chave do Google", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("token do Slack", re.compile(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b")),
    ("senha escrita no código",
     re.compile(r"(?i)\b\w*(password|passwd|senha|secret|api_key|apikey|token)\w*\s*[:=]\s*['\"][^'\"\s]{6,}['\"]")),
]

INSTALAR = re.compile(r"(?im)^#{1,4}.*(instala|install|requisito|requirement|depend|setup|configura|build|compila)")
RODAR = re.compile(r"(?im)^#{1,4}.*(rodar|executa|uso|usar|usage|run|como usar|getting started|in[ií]cio r[aá]pido|quick ?start)")
ESTRUTURA = re.compile(r"(?im)^#{1,4}.*(estrutura|structure|organiza|pastas|diret[oó]rios|folders)")
HARDWARE = re.compile(r"(?im)^#{1,4}.*(hardware|interface|t[oó]pico|topic|pinagem|pinout|protocolo|protocol|sensor|dispositivo|device|n[oó]s|nodes|api)")
CONFIG_REAL = re.compile(r"(?i)^(\.env|config\.(ya?ml|json|ini|toml)|settings\.(ya?ml|json|ini|toml)|secrets?\.(ya?ml|json))$")
CONFIG_EXEMPLO = re.compile(r"(?i)(example|exemplo|sample|template|modelo)")
CONVENCIONAL = re.compile(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([^)]+\))?!?: .+")


def arquivos(raiz):
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s not in IGNORAR]
        for n in nomes:
            yield Path(pasta) / n


def ler(caminho):
    try:
        if caminho.stat().st_size > MAX_BYTES:
            return ""
        dados = caminho.read_bytes()
    except OSError:
        return ""
    if b"\x00" in dados[:4096]:
        return ""
    return dados.decode("utf-8", errors="replace")


def api(caminho, token):
    req = urllib.request.Request(f"https://api.github.com/{caminho}",
                                 headers={"Accept": "application/vnd.github+json",
                                          **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except Exception:
        return None


def achar(raiz, nomes):
    for n in os.listdir(raiz):
        if n.lower() in nomes:
            return raiz / n
    return None


def herdado(raiz, nomes, pastas, dono, token):
    for p in pastas:
        base = raiz / p if p else raiz
        if base.is_dir() and any(n.lower() in nomes for n in os.listdir(base)):
            return True, "no próprio repositório"
    if dono:
        for p in pastas:
            listagem = api(f"repos/{dono}/.github/contents/{p}", token)
            if isinstance(listagem, list) and any(e.get("name", "").lower() in nomes for e in listagem):
                return True, "herdado da organização"
    return False, ""


def commits_no_padrao(raiz, quantidade=20):
    try:
        saida = subprocess.run(["git", "-C", str(raiz), "log", f"-{quantidade}", "--no-merges", "--format=%s"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30).stdout
    except Exception:
        return None
    linhas = [ln for ln in saida.splitlines() if ln.strip()]
    if not linhas:
        return None
    return sum(1 for ln in linhas if CONVENCIONAL.match(ln)), len(linhas)


def avaliar(raiz, repo, token):
    raiz = Path(raiz).resolve()
    dono = repo.split("/")[0] if repo else ""
    meta = api(f"repos/{repo}", token) if repo else None
    itens = []

    def item(num, titulo, nivel, ok, detalhe, dica):
        itens.append({"num": num, "titulo": titulo, "nivel": nivel, "ok": ok, "detalhe": detalhe, "dica": dica})

    readme = achar(raiz, {"readme.md", "readme.rst", "readme.txt", "readme"})
    texto = ler(readme) if readme else ""
    corpo = re.sub(r"(?m)^#.*$", "", texto)
    corpo = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>|\[!\[.*", "", corpo)
    palavras = len(re.findall(r"\w{3,}", corpo))
    item("1", "README explica o que é o projeto", "obrigatório", bool(readme) and palavras >= 40,
         f"{palavras} palavras de texto" if readme else "sem README",
         "Crie o README.md a partir do modelo do LARA e escreva 2 ou 3 frases sobre o que o projeto faz e para quê.")
    tem_instalar, tem_rodar = bool(INSTALAR.search(texto)), bool(RODAR.search(texto))
    item("2", "README tem como instalar e como rodar", "obrigatório", tem_instalar and tem_rodar,
         ", ".join(x for x, y in (("falta 'Como instalar'", not tem_instalar), ("falta 'Como rodar'", not tem_rodar)) if y) or "seções encontradas",
         "Acrescente ao README as seções '## Como instalar' e '## Como rodar', com os comandos.")
    item("3", "README descreve a estrutura de pastas", "recomendado", bool(ESTRUTURA.search(texto)), "",
         "Acrescente '## Estrutura' com uma linha por pasta principal.")

    licenca = achar(raiz, {"license", "license.md", "license.txt", "licence", "copying", "licenca", "licença"})
    item("4", "Licença", "obrigatório", bool(licenca) or bool(meta and meta.get("license")),
         licenca.name if licenca else "",
         "No GitHub: Add file → Create new file → nome LICENSE → Choose a license template (veja a licença sugerida na política do LARA).")

    descricao = (meta or {}).get("description") or ""
    topics = (meta or {}).get("topics") or []
    item("5a", "Descrição do repositório", "obrigatório", bool(descricao.strip()) if meta else None,
         descricao[:60] if descricao else ("não consultado" if not meta else "vazia"),
         "Na página do repositório, clique na engrenagem ao lado de 'About' e escreva uma frase.")
    item("5b", "Topics do repositório", "recomendado", (len(topics) > 0) if meta else None,
         ", ".join(topics[:6]) if topics else "",
         "Mesmo lugar do 'About': acrescente topics como python, ros2, imu, robotica.")

    item("6", ".gitignore", "obrigatório", (raiz / ".gitignore").is_file(), "",
         "Copie o .gitignore do repositório modelo do LARA (Python, C/C++ e ROS 2).")

    achados = []
    configs_reais, configs_exemplo = [], []
    for arq in arquivos(raiz):
        rel = arq.relative_to(raiz).as_posix()
        if CONFIG_REAL.match(arq.name):
            configs_reais.append(rel)
        if CONFIG_EXEMPLO.search(arq.name) and re.search(r"(?i)(\.env|config|settings|secret)", arq.name):
            configs_exemplo.append(rel)
        if CONFIG_EXEMPLO.search(rel) or "test" in rel.lower():
            continue
        conteudo = ler(arq)
        for nome, padrao in SEGREDOS:
            m = padrao.search(conteudo)
            if m:
                linha = conteudo[:m.start()].count("\n") + 1
                achados.append(f"{nome} em {rel}:{linha}")
                break
    item("7", "Nenhum segredo no código", "obrigatório", not achados, "; ".join(achados[:5]),
         "Troque a senha ou token já publicado, mova o valor para uma variável de ambiente e deixe só um arquivo de exemplo.")

    if configs_reais and not configs_exemplo:
        ok8, det8 = False, "configuração real sem exemplo: " + ", ".join(configs_reais[:3])
    elif configs_exemplo:
        ok8, det8 = True, ", ".join(configs_exemplo[:3])
    else:
        ok8, det8 = True, "o projeto não usa arquivo de configuração local"
    item("8", "Exemplo de configuração", "recomendado", ok8, det8,
         "Crie uma cópia do arquivo de configuração com valores de exemplo (ex.: config.example.yaml) e ignore o real no .gitignore.")

    for num, titulo, nomes, pastas in (
            ("9", "Guia de contribuição", {"contributing.md"}, ["", ".github", "docs"]),
            ("10", "Código de conduta", {"code_of_conduct.md"}, ["", ".github", "docs"]),
            ("11", "Modelos de issue e pull request", {"pull_request_template.md", "issue_template"}, [".github", ""])):
        ok, origem = herdado(raiz, nomes, pastas, dono, token)
        item(num, titulo, "herdado", ok, origem, "A organização ainda não fornece este arquivo; avise o responsável pelo repositório .github.")

    fluxos = raiz / ".github" / "workflows"
    item("12", "Verificação automática ligada", "obrigatório",
         fluxos.is_dir() and any(fluxos.glob("*.y*ml")), "",
         "Aba Actions → New workflow → 'Qualidade LARA' → Configure → Commit.")
    docs_hw = bool(HARDWARE.search(texto)) or any((raiz / d).is_dir() for d in ("docs", "doc", "documentacao"))
    item("13", "Hardware e interfaces documentados", "recomendado", docs_hw, "",
         "Acrescente '## Hardware e interfaces' (pinagem, portas, tópicos ROS) no README ou crie a pasta docs/.")

    commits = commits_no_padrao(raiz)
    return itens, commits


def nota(itens):
    contados = [i for i in itens if i["ok"] is not None]
    return round(100 * sum(1 for i in contados if i["ok"]) / max(len(contados), 1))


def resumo(itens, commits, repo):
    simbolo = {True: "✅", False: "❌", None: "➖"}
    faltam = [i for i in itens if i["nivel"] == "obrigatório" and i["ok"] is False]
    avisos = [i for i in itens if i["nivel"] in ("recomendado", "herdado") and i["ok"] is False]
    linhas = [f"## Checklist do LARA — {repo or 'repositório local'}", "",
              f"**Nota: {nota(itens)}%** dos itens verificáveis atendidos. "
              + ("**Aprovado** ✅" if not faltam else f"**Faltam {len(faltam)} item(ns) obrigatório(s)** ❌"), "",
              "| # | Item | Nível | Resultado | Detalhe |", "|---|---|---|---|---|"]
    for i in itens:
        r = "⚠️" if i["ok"] is False and i["nivel"] != "obrigatório" else simbolo[i["ok"]]
        linhas.append(f"| {i['num']} | {i['titulo']} | {i['nivel']} | {r} | {i['detalhe']} |")
    if commits:
        linhas += ["", f"Mensagens de *commit* no padrão `tipo: o que mudou`: **{commits[0]} de {commits[1]}** "
                       "(informativo, não bloqueia)."]
    if faltam or avisos:
        linhas += ["", "### Como resolver", ""]
        for i in faltam + avisos:
            linhas.append(f"- **{i['titulo']}** ({i['nivel']}): {i['dica']}")
    linhas += ["", "Regras e porquês: [política dos repositórios do LARA](https://github.com/"
               + (repo.split('/')[0] if repo else "Lara-UnB-Staging") + "/.github/blob/main/POLITICA.md)."]
    return "\n".join(linhas), not faltam


def main():
    p = argparse.ArgumentParser(description="Confere um repositório contra o checklist do LARA.")
    p.add_argument("pasta", nargs="?", default=".")
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    p.add_argument("--json", help="grava o resultado em JSON neste caminho")
    p.add_argument("--nao-bloquear", action="store_true", help="sempre sai com código 0")
    a = p.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    itens, commits = avaliar(a.pasta, a.repo, token)
    texto, aprovado = resumo(itens, commits, a.repo)
    print(texto)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write(texto + "\n")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"repositorio": a.repo, "nota": nota(itens), "aprovado": aprovado, "itens": itens,
                       "commits_no_padrao": commits}, f, ensure_ascii=False, indent=2)
    sys.exit(0 if aprovado or a.nao_bloquear else 1)


if __name__ == "__main__":
    main()
