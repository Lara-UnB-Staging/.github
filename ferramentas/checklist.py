"""Confere um repositório contra o checklist do LARA (17 itens).

Lê os arquivos da pasta e, quando há ``--repo``, consulta a API do GitHub para a
descrição, os topics, a licença e os arquivos herdados do repositório ``.github``
da organização. Mostra um resumo em português, com "Como resolver" para cada item
que falta, e sai com código 1 se faltar algum item obrigatório.

Uso::

    python checklist.py . --repo lara-unb/meu-projeto --json checklist.json
"""

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

IGNORAR = {".git", ".lara-ferramentas", "node_modules", "build", "install", "log", "venv", ".venv", "__pycache__",
           "devel"}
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
RODAR = re.compile(r"(?im)^#{1,4}.*(rodar|executa|uso|usar|usage|run|como usar|getting started"
                   r"|in[ií]cio r[aá]pido|quick ?start)")
ESTRUTURA = re.compile(r"(?im)^#{1,4}.*(estrutura|structure|organiza|pastas|diret[oó]rios|folders)")
HARDWARE = re.compile(r"(?im)^#{1,4}.*(hardware|interface|t[oó]pico|topic|pinagem|pinout|protocolo|protocol|sensor"
                      r"|dispositivo|device|n[oó]s|nodes|api)")
CONFIG_REAL = re.compile(r"(?i)^(\.env|config\.(ya?ml|json|ini|toml)|settings\.(ya?ml|json|ini|toml)"
                         r"|secrets?\.(ya?ml|json))$")
TEXTO_DO_MODELO = re.compile(r"(?m)^#\s*Nome do projeto\s*$|Em duas ou três frases: o que este projeto faz")
CONFIG_EXEMPLO = re.compile(r"(?i)(example|exemplo|sample|template|modelo)")
CONVENCIONAL = re.compile(r"^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([^)]+\))?!?: .+")
AMBIENTE = re.compile(r"(?im)^#{1,4}.*(ambiente testado|ambiente de teste|tested (on|environment)|compatibilidade"
                      r"|compatibility|vers[õo]es testadas|requisitos de sistema)")
CATKIN = re.compile(r"<buildtool_depend>\s*catkin\s*<|find_package\s*\(\s*catkin|catkin_package\s*\(")
PYTHON2 = re.compile(r"(?m)^\s*print\s+(?![\s(=])[\"'\w%]|^\s*except\s+[\w.]+\s*,\s*\w+\s*:")
LEGADO_CITADO = {"ROS 1": re.compile(r"(?i)\b(noetic|melodic|kinetic|lunar|indigo|jade|ros\s*1)\b"),
                 "Python 2": re.compile(r"(?i)python\s*2")}
DEMO = re.compile(r"(?im)^#{1,4}.*(demonstra|resultado|results?|demo\b|funcionando|galeria|gallery|v[íi]deo"
                  r"|screenshots?|imagens|fotos?)")
MIDIA = re.compile(r"(?i)(youtube\.com|youtu\.be|vimeo\.com|\.gif\b|\.mp4\b|\.webm\b)")


def arquivos(raiz):
    """Percorre a pasta e devolve todos os arquivos, pulando as pastas de ``IGNORAR``.

    Args:
        raiz: Pasta do repositório.

    Yields:
        Caminho de cada arquivo encontrado.
    """
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s not in IGNORAR]
        for n in nomes:
            yield Path(pasta) / n


def ler(caminho):
    """Lê um arquivo de texto sem quebrar em arquivos grandes ou binários.

    Args:
        caminho: Arquivo a ler.

    Returns:
        O conteúdo como texto, ou ``""`` se o arquivo passar de ``MAX_BYTES``,
        for binário ou não puder ser aberto.
    """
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
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except (OSError, ValueError):
        return None


def achar(raiz, nomes):
    """Procura na raiz um arquivo cujo nome, em minúsculas, esteja em ``nomes``.

    Args:
        raiz: Pasta do repositório.
        nomes: Nomes aceitos, em minúsculas (ex.: ``{"readme.md", "readme"}``).

    Returns:
        O caminho do primeiro arquivo encontrado, ou ``None``.
    """
    for n in os.listdir(raiz):
        if n.lower() in nomes:
            return raiz / n
    return None


def herdado(raiz, nomes, pastas, dono, token):
    """Confere se um arquivo existe no repositório ou vem do ``.github`` da organização.

    Arquivos como CONTRIBUTING e CODE_OF_CONDUCT valem para todos os repositórios
    quando estão no repositório ``.github`` da organização, então não precisam ser
    copiados para cada projeto.

    Args:
        raiz: Pasta do repositório.
        nomes: Nomes aceitos, em minúsculas.
        pastas: Subpastas onde procurar (``""`` é a raiz).
        dono: Organização dona do repositório; vazio pula a consulta à API.
        token: Token de acesso à API.

    Returns:
        Par ``(encontrado, origem)``, em que origem diz de onde veio o arquivo.
    """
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
    """Conta quantos dos últimos commits seguem o padrão ``tipo: o que mudou``.

    Args:
        raiz: Pasta do repositório (precisa ter o histórico do git).
        quantidade: Quantos commits olhar, do mais novo para o mais antigo.

    Returns:
        Par ``(no_padrao, total)``, ou ``None`` se não houver histórico.
    """
    try:
        saida = subprocess.run(["git", "-C", str(raiz), "log", f"-{quantidade}", "--no-merges", "--format=%s"],
                               check=False, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    linhas = [ln for ln in saida.splitlines() if ln.strip()]
    if not linhas:
        return None
    return sum(1 for ln in linhas if CONVENCIONAL.match(ln)), len(linhas)


def novo_item(num, titulo, nivel, ok, detalhe, dica):
    """Monta o registro de um item do checklist.

    Args:
        num: Número do item no CHECKLIST.md (ex.: ``"5a"``).
        titulo: Texto curto que aparece na tabela.
        nivel: ``"obrigatório"``, ``"recomendado"`` ou ``"herdado"``.
        ok: ``True`` atendido, ``False`` não atendido, ``None`` não verificável.
        detalhe: O que foi encontrado (aparece na coluna Detalhe).
        dica: Como resolver, em uma frase, para quem não é da área de software.

    Returns:
        Dicionário com os campos acima.
    """
    return {"num": num, "titulo": titulo, "nivel": nivel, "ok": ok, "detalhe": detalhe, "dica": dica}


def itens_readme(raiz):
    """Avalia os itens 1, 2, 3 e 13, que dependem do README.

    Args:
        raiz: Pasta do repositório.

    Returns:
        Lista de itens.
    """
    readme = achar(raiz, {"readme.md", "readme.rst", "readme.txt", "readme"})
    texto = ler(readme) if readme else ""
    # Títulos, imagens, selos e HTML não contam como texto explicativo.
    corpo = re.sub(r"(?m)^#.*$", "", texto)
    corpo = re.sub(r"!\[[^\]]*\]\([^)]*\)|<[^>]+>|\[!\[.*", "", corpo)
    palavras = len(re.findall(r"\w{3,}", corpo))
    faltas = [nome for nome, padrao in (("falta 'Como instalar'", INSTALAR), ("falta 'Como rodar'", RODAR))
              if not padrao.search(texto)]
    docs_hw = bool(HARDWARE.search(texto)) or any((raiz / d).is_dir() for d in ("docs", "doc", "documentacao"))
    do_modelo = bool(TEXTO_DO_MODELO.search(texto)) and \
        not os.environ.get("GITHUB_REPOSITORY", "").endswith("/modelo-repositorio")
    if not readme:
        detalhe_1 = "sem README"
    elif do_modelo:
        detalhe_1 = "o README ainda tem o texto do modelo"
    else:
        detalhe_1 = f"{palavras} palavras de texto"
    return [
        novo_item("1", "README explica o que é o projeto", "obrigatório",
                  bool(readme) and palavras >= 40 and not do_modelo, detalhe_1,
                  "Troque o título 'Nome do projeto' e o parágrafo de exemplo do modelo por 2 ou 3 frases sobre o "
                  "que o seu projeto faz e para quê; o prompt do README faz isso por você."
                  if do_modelo else
                  "Crie o README.md a partir do modelo do LARA e escreva 2 ou 3 frases sobre o que o projeto "
                  "faz e para quê."),
        novo_item("2", "README tem como instalar e como rodar", "obrigatório", not faltas,
                  ", ".join(faltas) or "seções encontradas",
                  "Acrescente ao README as seções '## Como instalar' e '## Como rodar', com os comandos."),
        novo_item("3", "README descreve a estrutura de pastas", "recomendado", bool(ESTRUTURA.search(texto)), "",
                  "Acrescente '## Estrutura' com uma linha por pasta principal."),
        novo_item("13", "Hardware e interfaces documentados", "recomendado", docs_hw, "",
                  "Acrescente '## Hardware e interfaces' (pinagem, portas, tópicos ROS) no README ou crie a "
                  "pasta docs/."),
    ]


def itens_repositorio(raiz, meta):
    """Avalia os itens 4, 5a, 5b, 6 e 12: licença, descrição, topics, .gitignore e verificação automática.

    Args:
        raiz: Pasta do repositório.
        meta: Dados do repositório na API do GitHub, ou ``None`` se não foi possível consultar.

    Returns:
        Lista de itens.
    """
    licenca = achar(raiz, {"license", "license.md", "license.txt", "licence", "copying", "licenca", "licença"})
    descricao = (meta or {}).get("description") or ""
    topics = (meta or {}).get("topics") or []
    fluxos = raiz / ".github" / "workflows"
    return [
        novo_item("4", "Licença", "obrigatório", bool(licenca) or bool(meta and meta.get("license")),
                  licenca.name if licenca else "",
                  "No GitHub: Add file → Create new file → nome LICENSE → Choose a license template (veja a "
                  "licença sugerida na política do LARA)."),
        novo_item("5a", "Descrição do repositório", "obrigatório", bool(descricao.strip()) if meta else None,
                  descricao[:60] if descricao else ("não consultado" if not meta else "vazia"),
                  "Na página do repositório, clique na engrenagem ao lado de 'About' e escreva uma frase."),
        novo_item("5b", "Topics do repositório", "recomendado", (len(topics) > 0) if meta else None,
                  ", ".join(topics[:6]) if topics else "",
                  "Mesmo lugar do 'About': acrescente topics como python, ros2, imu, robotica."),
        novo_item("6", ".gitignore", "obrigatório", (raiz / ".gitignore").is_file(), "",
                  "Copie o .gitignore do repositório modelo do LARA (Python, C/C++ e ROS 2)."),
        novo_item("12", "Verificação automática ligada", "obrigatório",
                  fluxos.is_dir() and any(fluxos.glob("*.y*ml")), "",
                  "Aba Actions → New workflow → 'Qualidade LARA' → Configure → Commit."),
    ]


def itens_seguranca(raiz):
    """Avalia os itens 7 (segredos no código) e 8 (exemplo de configuração).

    Arquivos de exemplo e de teste não são procurados, porque costumam ter valores
    falsos de propósito.

    Args:
        raiz: Pasta do repositório.

    Returns:
        Lista de itens.
    """
    achados, configs_reais, configs_exemplo = [], [], []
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
            achado = padrao.search(conteudo)
            if achado:
                achados.append(f"{nome} em {rel}:{conteudo[:achado.start()].count(chr(10)) + 1}")
                break
    if configs_reais and not configs_exemplo:
        ok8, det8 = False, "configuração real sem exemplo: " + ", ".join(configs_reais[:3])
    else:
        ok8, det8 = True, ", ".join(configs_exemplo[:3]) or "o projeto não usa arquivo de configuração local"
    return [
        novo_item("7", "Nenhum segredo no código", "obrigatório", not achados, "; ".join(achados[:5]),
                  "Troque a senha ou token já publicado, mova o valor para uma variável de ambiente e deixe "
                  "só um arquivo de exemplo."),
        novo_item("8", "Exemplo de configuração", "recomendado", ok8, det8,
                  "Crie uma cópia do arquivo de configuração com valores de exemplo (ex.: config.example.yaml) "
                  "e ignore o real no .gitignore."),
    ]


def itens_herdados(raiz, dono, token):
    """Avalia os itens 9, 10 e 11, que podem vir do repositório ``.github`` da organização.

    Args:
        raiz: Pasta do repositório.
        dono: Organização dona do repositório.
        token: Token de acesso à API.

    Returns:
        Lista de itens.
    """
    itens = []
    for num, titulo, nomes, pastas in (
            ("9", "Guia de contribuição", {"contributing.md"}, ["", ".github", "docs"]),
            ("10", "Código de conduta", {"code_of_conduct.md"}, ["", ".github", "docs"]),
            ("11", "Modelos de issue e pull request", {"pull_request_template.md", "issue_template"},
             [".github", ""])):
        ok, origem = herdado(raiz, nomes, pastas, dono, token)
        itens.append(novo_item(num, titulo, "herdado", ok, origem,
                               "A organização ainda não fornece este arquivo; avise o responsável pelo "
                               "repositório .github."))
    return itens


def plataformas_legadas(raiz):
    """Descobre se o projeto usa plataforma que não recebe mais atualização (ROS 1 ou Python 2).

    ROS 1 é reconhecido pelo catkin no ``package.xml`` ou no ``CMakeLists.txt``; Python 2,
    pelo ``print`` sem parênteses ou pelo ``except Erro, e:``.

    Args:
        raiz: Pasta do repositório.

    Returns:
        Lista com ``"ROS 1"`` e/ou ``"Python 2"``.
    """
    legado = []
    for arq in arquivos(raiz):
        nome = arq.name.lower()
        if "ROS 1" not in legado and nome in ("package.xml", "cmakelists.txt") and CATKIN.search(ler(arq)):
            legado.append("ROS 1")
        elif "Python 2" not in legado and nome.endswith(".py") and PYTHON2.search(ler(arq)):
            legado.append("Python 2")
        if len(legado) == 2:
            break
    return legado


def secao(texto, padrao):
    """Devolve o texto de uma seção do README, do título até o próximo título do mesmo nível ou acima.

    Args:
        texto: Conteúdo do README.
        padrao: Expressão que reconhece a linha de título.

    Returns:
        O texto da seção, ou ``""`` se não houver.
    """
    m = padrao.search(texto)
    if not m:
        return ""
    nivel = len(re.match(r"#+", texto[m.start():]).group())
    resto = texto[m.end():]
    fim = re.search(r"(?m)^#{1,%d}\s" % nivel, resto)
    return resto[:fim.start()] if fim else resto


def itens_ambiente_e_vitrine(raiz):
    """Avalia os itens 15 (ambiente testado), 16 (demonstração e resultados) e 17 (como citar).

    O item 15 é obrigatório quando o projeto usa ROS 1 ou Python 2: usar uma plataforma
    antiga é permitido (às vezes o estudo exige), mas quem chegar depois precisa saber em
    que versões o projeto funcionava.

    Args:
        raiz: Pasta do repositório.

    Returns:
        Lista de itens.
    """
    readme = achar(raiz, {"readme.md", "readme.rst", "readme.txt", "readme"})
    texto = ler(readme) if readme else ""
    ambiente = secao(texto, AMBIENTE)
    legado = plataformas_legadas(raiz)
    nao_citado = [p for p in legado if not LEGADO_CITADO[p].search(ambiente)]
    if legado:
        ok15 = bool(ambiente) and not nao_citado
        det15 = ("usa " + " e ".join(legado) + "; " + ("seção encontrada" if ok15 else
                 "falta a seção 'Ambiente testado'" if not ambiente else "a seção não cita " + ", ".join(nao_citado)))
    else:
        ok15, det15 = bool(ambiente), "seção encontrada" if ambiente else ""
    demo = bool(DEMO.search(texto)) or bool(MIDIA.search(texto))
    return [
        novo_item("15", "Ambiente testado (versões em que o projeto funciona)",
                  "obrigatório" if legado else "recomendado", ok15, det15,
                  "Acrescente ao README a seção '## Ambiente testado' com sistema, ROS, Python e placa usados e, "
                  "se for versão antiga, o motivo (ex.: 'ROS 1 Noetic: o driver do sensor só existe para ROS 1')."),
        novo_item("16", "Demonstração e resultados", "recomendado", demo, "",
                  "Mostre que funciona: acrescente '## Demonstração' com foto, GIF, vídeo ou gráfico de resultado, "
                  "e o que a pessoa deve ver ao rodar."),
        novo_item("17", "Como citar (CITATION.cff)", "recomendado", (raiz / "CITATION.cff").is_file(), "",
                  "Copie o CITATION.cff do repositório modelo e troque título, autores e ano; o GitHub passa a "
                  "mostrar o botão 'Cite this repository'."),
    ]


def avaliar(raiz, repo, token):
    """Avalia todos os itens do checklist.

    Args:
        raiz: Pasta do repositório.
        repo: Nome completo no GitHub (``dono/nome``); vazio avalia só os arquivos.
        token: Token de acesso à API.

    Returns:
        Par ``(itens, commits)``: a lista de itens em ordem de número e o
        resultado de ``commits_no_padrao``.
    """
    raiz = Path(raiz).resolve()
    meta = api(f"repos/{repo}", token) if repo else None
    itens = (itens_readme(raiz) + itens_repositorio(raiz, meta) + itens_seguranca(raiz)
             + itens_herdados(raiz, repo.split("/")[0] if repo else "", token) + itens_ambiente_e_vitrine(raiz))
    itens.sort(key=lambda i: (int(re.match(r"\d+", i["num"]).group()), i["num"]))
    return itens, commits_no_padrao(raiz)


def nota(itens):
    """Calcula a porcentagem de itens atendidos, sem contar os que não puderam ser verificados.

    Args:
        itens: Lista devolvida por ``avaliar``.

    Returns:
        Nota de 0 a 100.
    """
    contados = [i for i in itens if i["ok"] is not None]
    return round(100 * sum(1 for i in contados if i["ok"]) / max(len(contados), 1))


def resumo(itens, commits, repo):
    """Monta o resumo em Markdown que aparece na página da execução.

    Args:
        itens: Lista devolvida por ``avaliar``.
        commits: Resultado de ``commits_no_padrao``.
        repo: Nome completo do repositório, usado no título.

    Returns:
        Par ``(texto, aprovado)``; aprovado é falso se faltar item obrigatório.
    """
    simbolo = {True: "ok", False: "falta", None: "—"}
    faltam = [i for i in itens if i["nivel"] == "obrigatório" and i["ok"] is False]
    avisos = [i for i in itens if i["nivel"] in ("recomendado", "herdado") and i["ok"] is False]
    linhas = [f"## Checklist do LARA — {repo or 'repositório local'}", "",
              f"**Nota: {nota(itens)}%** dos itens verificáveis atendidos. "
              + ("**Aprovado**" if not faltam else f"**Faltam {len(faltam)} item(ns) obrigatório(s)**"), "",
              "| # | Item | Nível | Resultado | Detalhe |", "|---|---|---|---|---|"]
    for i in itens:
        r = "aviso" if i["ok"] is False and i["nivel"] != "obrigatório" else simbolo[i["ok"]]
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
    """Lê os argumentos, avalia o repositório, mostra o resumo e define o código de saída."""
    p = argparse.ArgumentParser(description="Confere um repositório contra o checklist do LARA.")
    p.add_argument("pasta", nargs="?", default=".")
    p.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", ""))
    p.add_argument("--json", help="grava o resultado em JSON neste caminho")
    p.add_argument("--nao-bloquear", action="store_true", help="sempre sai com código 0")
    a = p.parse_args()
    # O console do Windows não usa UTF-8 por padrão e quebraria ao mostrar acentos.
    sys.stdout.reconfigure(encoding="utf-8")
    token = os.environ.get("GITHUB_TOKEN", "")
    itens, commits = avaliar(a.pasta, a.repo, token)
    texto, aprovado = resumo(itens, commits, a.repo)
    print(texto)
    if os.environ.get("GITHUB_ACTIONS"):
        # Anotação do GitHub Actions: aparece no resumo da execução, mesmo para quem não fez login.
        for i in itens:
            if i["nivel"] == "obrigatório" and i["ok"] is False:
                print(f"::error title=LARA: item {i['num']} do checklist::{i['titulo']}. {i['dica']}")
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
