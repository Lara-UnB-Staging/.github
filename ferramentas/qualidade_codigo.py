"""Mede a qualidade do código Python e C/C++ de um repositório.

Python: Flake8 (erros que impedem rodar e avisos de estilo), pylint (nota de 0 a 10) e a
porcentagem de arquivos e funções com docstring.
C/C++: cppcheck (possíveis erros e sugestões de estilo) e a porcentagem de funções com
comentário Doxygen (``/** ... */`` ou ``///``) logo acima.

Rigor ponderado (ver POLITICA.md): o repositório inteiro é só medido; o que **bloqueia** é
o que impede outra pessoa de usar o código e o que acabou de entrar. Bloqueia:

* erro que impede o Python de rodar (sintaxe inválida, nome inexistente);
* no código novo ou alterado (com ``--base``): função, classe ou arquivo novo sem
  explicação (docstring em Python, Doxygen em C/C++) e erro grave do cppcheck.

Código em Python 2 não é erro: com o Docker disponível, os arquivos que não abrem no
Python 3 são conferidos no Python 2.7 e, se abrirem, contam como legado (a declaração
fica a cargo do item 15 do checklist).

Uso::

    python qualidade_codigo.py . --json codigo.json
    python qualidade_codigo.py . --base origin/main
"""

import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

IGNORAR = {".git", ".lara-ferramentas", "node_modules", "build", "install", "log", "venv", ".venv", "__pycache__",
           "devel", "third_party", "thirdparty", "vendor", "external", "dependencies", "deps", "submodules"}
EXT_PY = (".py",)
EXT_C = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".ino")
FUNCAO_C = re.compile(r"^[A-Za-z_][\w:<>,\s\*&]*?[\s\*&]([A-Za-z_]\w*(?:::[A-Za-z_~]\w*)?)"
                      r"\s*\([^;{}]*\)\s*(const)?\s*\{?\s*$")
DECLARACAO_C = re.compile(r"^[A-Za-z_][\w:<>,\s\*&]*?[\s\*&]([A-Za-z_]\w*)\s*\([^;{}]*\)\s*(const)?\s*;\s*$")
NAO_FUNCAO_C = {"if", "for", "while", "switch", "return", "else", "do", "sizeof", "catch"}
DEF_PY = re.compile(r"^(\s*)(?:async\s+)?(def|class)\s+(\w+)")
INICIO_DOCSTRING = re.compile(r"^\s*[rRuUbB]?(\"\"\"|'''|\"|')")
IMAGEM_PYTHON2 = "python:2.7-slim"


def arquivos(raiz, exts):
    """Lista os arquivos com as extensões pedidas, pulando bibliotecas de terceiros.

    Args:
        raiz: Pasta do repositório.
        exts: Extensões aceitas, em minúsculas (ex.: ``(".py",)``).

    Returns:
        Lista de caminhos.
    """
    achados = []
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s.lower() not in IGNORAR]
        achados += [Path(pasta) / n for n in nomes if n.lower().endswith(exts)]
    return achados


def linhas(lista):
    """Conta as linhas não vazias de uma lista de arquivos.

    Args:
        lista: Arquivos a contar.

    Returns:
        Total de linhas com algum conteúdo.
    """
    total = 0
    for a in lista:
        try:
            with open(a, encoding="utf-8", errors="replace") as f:
                total += sum(1 for ln in f if ln.strip())
        except OSError:
            pass
    return total


def rodar(cmd, limite=900):
    """Roda um programa externo e devolve tudo o que ele escreveu.

    Args:
        cmd: Comando e argumentos, em lista.
        limite: Tempo máximo em segundos.

    Returns:
        Saída padrão e de erro juntas, ou ``None`` se o programa não existir ou
        passar do tempo.
    """
    try:
        r = subprocess.run(cmd, check=False, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=limite)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    return r.stdout + r.stderr


def relativo(texto, raiz):
    """Tira o caminho da pasta do repositório das mensagens, para ficarem curtas.

    Args:
        texto: Mensagem com caminhos completos.
        raiz: Pasta do repositório.

    Returns:
        A mensagem com caminhos relativos e barras ``/``.
    """
    return texto.replace(str(raiz) + os.sep, "").replace(str(raiz) + "/", "").replace("\\", "/")


def exclusoes():
    """Devolve as pastas ignoradas no formato aceito pelo Flake8 e pelo pylint."""
    return ",".join(sorted(IGNORAR))


def documentacao_python(lista):
    """Conta quantos arquivos, classes e funções Python têm docstring.

    Args:
        lista: Arquivos ``.py`` encontrados.

    Returns:
        Par ``(documentados, total)``. Arquivos que não abrem ou têm erro de sintaxe
        ficam de fora da conta.
    """
    documentados = total = 0
    for arquivo in lista:
        try:
            with warnings.catch_warnings():
                # Avisos sobre o código do aluno (ex.: "\d" fora de string r"") não interessam aqui.
                warnings.simplefilter("ignore")
                arvore = ast.parse(Path(arquivo).read_text(encoding="utf-8", errors="replace"))
        except (OSError, SyntaxError, ValueError):
            continue
        # __init__.py vazio só marca a pasta como pacote: não precisa de explicação.
        alvos = [arvore] if arvore.body else []
        alvos += [n for n in ast.walk(arvore) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
        total += len(alvos)
        documentados += sum(1 for n in alvos if ast.get_docstring(n))
    return documentados, total


def tem_doxygen_acima(texto, i):
    """Diz se a linha ``i`` tem um comentário Doxygen logo acima.

    Args:
        texto: Linhas do arquivo.
        i: Índice da linha da função.

    Returns:
        ``True`` se a linha anterior não vazia fecha um bloco ``/** ... */`` ou é ``///``.
    """
    anteriores = [ln.strip() for ln in texto[max(0, i - 30):i] if ln.strip()]
    return bool(anteriores) and (anteriores[-1].startswith("///") or
                                 (anteriores[-1].endswith("*/") and any(ln.startswith("/**") for ln in anteriores)))


def fim_do_bloco_c(texto, i):
    """Acha a linha em que termina o corpo de uma função C/C++, contando chaves.

    Args:
        texto: Linhas do arquivo.
        i: Índice da linha onde a função começa.

    Returns:
        Índice da linha com a chave que fecha o corpo, ou ``i`` se não houver corpo.
    """
    profundidade, abriu = 0, False
    for j in range(i, min(len(texto), i + 3000)):
        linha = re.sub(r"//.*$|\"(\\.|[^\"\\])*\"|'(\\.|[^'\\])*'", "", texto[j])
        profundidade += linha.count("{") - linha.count("}")
        abriu = abriu or "{" in linha
        if abriu and profundidade <= 0:
            return j
        if not abriu and j > i + 3 and ";" in linha:
            return i
    return i


def funcoes_c(texto):
    """Lista as definições de função de um arquivo C/C++ e as declarações documentadas.

    Args:
        texto: Linhas do arquivo.

    Returns:
        Par ``(definicoes, documentadas_no_cabecalho)``. Cada definição é uma tupla
        ``(nome, linha_inicial, linha_final, tem_doxygen)`` com linhas contadas a partir de 1.
    """
    definicoes, documentadas = [], set()
    for i, atual in enumerate(texto):
        definicao = FUNCAO_C.match(atual)
        declaracao = DECLARACAO_C.match(atual)
        if definicao and definicao.group(1).split("::")[-1] not in NAO_FUNCAO_C:
            definicoes.append((definicao.group(1), i + 1, fim_do_bloco_c(texto, i) + 1, tem_doxygen_acima(texto, i)))
        elif declaracao and tem_doxygen_acima(texto, i):
            documentadas.add(declaracao.group(1))
    return definicoes, documentadas


def ler_linhas(arquivo):
    """Lê um arquivo de texto como lista de linhas, ou devolve ``None`` se não abrir."""
    try:
        return Path(arquivo).read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None


def documentacao_c(lista):
    """Conta quantas funções C/C++ têm comentário Doxygen.

    Vale o comentário acima da definição (``.c``/``.cpp``) ou acima da declaração no
    cabeçalho (``.h``), que é onde o Doxygen recomenda documentar. A detecção é
    aproximada (por padrão de texto, sem compilar), o que basta para acompanhar a
    evolução de um repositório ao longo do tempo.

    Args:
        lista: Arquivos C/C++ encontrados.

    Returns:
        Trio ``(documentadas, total, nomes_documentados_no_cabecalho)``.
    """
    definicoes, documentadas_no_cabecalho = [], set()
    for arquivo in lista:
        texto = ler_linhas(arquivo)
        if texto is None:
            continue
        achadas, documentadas = funcoes_c(texto)
        definicoes += achadas
        documentadas_no_cabecalho |= documentadas
    documentadas = sum(1 for nome, _, _, acima in definicoes if acima or nome in documentadas_no_cabecalho)
    return documentadas, len(definicoes), documentadas_no_cabecalho


def linhas_alteradas(raiz, base):
    """Descobre, pelo git, quais linhas de cada arquivo são novas ou foram alteradas.

    Args:
        raiz: Pasta do repositório.
        base: Commit de comparação (a base do pull request ou o commit anterior ao envio).

    Returns:
        Par ``(alteradas, novos)``: dicionário ``caminho relativo -> conjunto de linhas``
        e conjunto dos arquivos criados. ``None`` quando não há base para comparar.
    """
    if not base or set(base) == {"0"}:
        return None
    try:
        r = subprocess.run(["git", "-C", str(raiz), "-c", "core.quotepath=false", "diff", "-U0", "--no-color",
                            "--no-renames", "--diff-filter=AM", base, "HEAD", "--"], check=False,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    if r.returncode != 0:
        return None
    alteradas, novos, atual, criado = {}, set(), None, False
    for ln in r.stdout.splitlines():
        if ln.startswith("--- "):
            criado = ln == "--- /dev/null"
        elif ln.startswith("+++ "):
            atual = ln[6:] if ln.startswith("+++ b/") else None
            if atual and not any(parte.lower() in IGNORAR for parte in Path(atual).parts):
                alteradas.setdefault(atual, set())
                if criado:
                    novos.add(atual)
            else:
                atual = None
        elif ln.startswith("@@") and atual:
            m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@", ln)
            if m:
                inicio, quantidade = int(m.group(1)), int(m.group(2) or 1)
                alteradas[atual].update(range(inicio, inicio + quantidade))
    return alteradas, novos


def tem_docstring_por_texto(texto, i):
    """Diz se o ``def``/``class`` da linha ``i`` tem docstring, lendo o texto (serve para Python 2).

    Args:
        texto: Linhas do arquivo.
        i: Índice da linha do ``def`` ou ``class``.

    Returns:
        ``True`` se a primeira linha com conteúdo depois do cabeçalho abre uma string.
    """
    j = i
    while j < len(texto) and not texto[j].split("#")[0].rstrip().endswith(":"):
        j += 1
    for seguinte in texto[j + 1:j + 6]:
        if seguinte.strip():
            return bool(INICIO_DOCSTRING.match(seguinte))
    return False


def blocos_por_texto(texto):
    """Lista funções e classes lendo o texto linha a linha, para arquivos que não abrem no Python 3.

    Args:
        texto: Conteúdo do arquivo.

    Returns:
        Par ``(blocos, docstring_do_arquivo)``, no mesmo formato de ``blocos_python``.
    """
    linhas_txt = texto.splitlines()
    blocos = []
    for i, ln in enumerate(linhas_txt):
        m = DEF_PY.match(ln)
        if not m:
            continue
        recuo, fim = len(m.group(1)), len(linhas_txt)
        for j in range(i + 1, len(linhas_txt)):
            if linhas_txt[j].strip() and len(linhas_txt[j]) - len(linhas_txt[j].lstrip()) <= recuo:
                fim = j
                break
        tipo = "classe" if m.group(2) == "class" else "função"
        blocos.append((tipo, m.group(3), i + 1, fim, tem_docstring_por_texto(linhas_txt, i)))
    primeira = next((ln for ln in linhas_txt if ln.strip() and not ln.startswith("#")), "")
    return blocos, bool(INICIO_DOCSTRING.match(primeira)) or not primeira


def blocos_python(texto):
    """Lista funções e classes de um arquivo Python com a faixa de linhas e se têm docstring.

    Usa a árvore do Python 3 e, se o arquivo não abrir nele (Python 2), cai para a leitura
    por texto.

    Args:
        texto: Conteúdo do arquivo.

    Returns:
        Par ``(blocos, docstring_do_arquivo)``. Cada bloco é uma tupla
        ``(tipo, nome, linha_inicial, linha_final, tem_docstring)``.
    """
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            arvore = ast.parse(texto)
    except (SyntaxError, ValueError):
        return blocos_por_texto(texto)
    blocos = []
    for n in ast.walk(arvore):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            tipo = "classe" if isinstance(n, ast.ClassDef) else "função"
            blocos.append((tipo, n.name, n.lineno, n.end_lineno, bool(ast.get_docstring(n))))
    return blocos, bool(ast.get_docstring(arvore)) or not arvore.body


def faltas_python(rel, texto, mudadas, novo):
    """Lista o que falta explicar num arquivo Python alterado.

    Args:
        rel: Caminho relativo do arquivo.
        texto: Conteúdo do arquivo.
        mudadas: Linhas novas ou alteradas.
        novo: ``True`` se o arquivo foi criado nesta mudança.

    Returns:
        Lista de mensagens ``arquivo:linha: o que falta``.
    """
    blocos, doc_arquivo = blocos_python(texto)
    faltas = [f"{rel}:1: arquivo novo sem docstring no topo dizendo o que ele faz"] if novo and not doc_arquivo else []
    for tipo, nome, ini, fim, doc in blocos:
        if doc or (nome.startswith("__") and nome.endswith("__")):
            continue
        tocado = ini in mudadas if tipo == "classe" else bool(mudadas & set(range(ini, fim + 1)))
        if tocado:
            faltas.append(f"{rel}:{ini}: {tipo} '{nome}' sem docstring")
    return faltas


def faltas_no_codigo_novo(raiz, mudancas, documentadas_no_cabecalho):
    """Lista o que falta explicar no código novo ou alterado.

    Regras (rigor ponderado): função nova ou com linha alterada precisa de explicação;
    classe só quando é nova; arquivo só quando é novo. Métodos especiais do Python
    (``__init__``, ``__str__``...) ficam de fora, como no *interrogate*.

    Args:
        raiz: Pasta do repositório.
        mudancas: Resultado de ``linhas_alteradas``.
        documentadas_no_cabecalho: Funções C/C++ documentadas na declaração do ``.h``.

    Returns:
        Lista de mensagens ``arquivo:linha: o que falta``.
    """
    alteradas, novos = mudancas
    faltas = []
    for rel, mudadas in sorted(alteradas.items()):
        if not mudadas or not (raiz / rel).is_file():
            continue
        if rel.lower().endswith(EXT_PY):
            texto = (raiz / rel).read_text(encoding="utf-8", errors="replace")
            faltas += faltas_python(rel, texto, mudadas, rel in novos)
        elif rel.lower().endswith(EXT_C):
            for nome, ini, fim, doc in funcoes_c(ler_linhas(raiz / rel) or [])[0]:
                if not doc and nome not in documentadas_no_cabecalho and mudadas & set(range(ini, fim + 1)):
                    faltas.append(f"{rel}:{ini}: função '{nome}' sem comentário Doxygen (/** ... */) acima")
    return faltas


def porcentagem(par):
    """Converte ``(parte, total)`` em porcentagem inteira, ou ``None`` se o total for zero."""
    return round(100 * par[0] / par[1]) if par[1] else None


def abrem_no_python2(raiz, rels):
    """Confere, num contêiner com Python 2.7, quais arquivos são Python 2 válido.

    Args:
        raiz: Pasta do repositório.
        rels: Caminhos relativos dos arquivos que não abriram no Python 3.

    Returns:
        Conjunto dos que abriram no Python 2.7. Vazio se o Docker não estiver disponível.
    """
    if not rels or not shutil.which("docker"):
        return set()
    programa = ("import sys\nfor f in sys.argv[1:]:\n    try:\n        compile(open(f).read() + '\\n', f, 'exec')\n"
                "        print('OK ' + f)\n    except SyntaxError:\n        pass\n")
    saida = rodar(["docker", "run", "--rm", "-v", f"{raiz}:/w", "-w", "/w", IMAGEM_PYTHON2, "python", "-c",
                   programa, *sorted(rels)], limite=600) or ""
    return {ln[3:].strip() for ln in saida.splitlines() if ln.startswith("OK ")}


def medir_python(raiz, lista):
    """Mede o código Python com Flake8 e pylint.

    Args:
        raiz: Pasta do repositório.
        lista: Arquivos ``.py`` encontrados.

    Returns:
        Dicionário com arquivos, linhas, erros que impedem rodar, arquivos em
        Python 2, problemas do Flake8 (total e por mil linhas), a nota do pylint e
        a porcentagem de arquivos, classes e funções com docstring.
    """
    graves = rodar([sys.executable, "-m", "flake8", "--select=E9,F63,F7,F82", "--exclude", exclusoes(),
                    "--format=%(path)s:%(row)d:%(code)s: %(text)s", str(raiz)]) or ""
    graves = [relativo(ln, raiz) for ln in graves.splitlines() if ln.strip()]
    sem_abrir = {g.split(":")[0] for g in graves if ":E999:" in g}
    python2 = abrem_no_python2(raiz, sem_abrir)
    graves = [re.sub(r":[A-Z]\d+:", ":", g, count=1) for g in graves if g.split(":")[0] not in python2]
    estilo = rodar([sys.executable, "-m", "flake8", "--count", "--exit-zero", "--max-line-length=120",
                    "--exclude", exclusoes(), str(raiz)]) or ""
    ultima = estilo.strip().splitlines()[-1:] or ["0"]
    qtd = int(ultima[0]) if ultima[0].strip().isdigit() else 0
    pyl = rodar([sys.executable, "-m", "pylint", "--exit-zero", "--disable=import-error", "--recursive=y",
                 "--max-line-length=120",
                 "--ignore=" + exclusoes(), str(raiz)]) or ""
    m = re.search(r"rated at (-?[\d.]+)/10", pyl)
    kloc = max(linhas(lista), 1) / 1000
    return {"arquivos": len(lista), "linhas": linhas(lista), "erros_que_impedem_rodar": graves,
            "python2": sorted(python2), "flake8_problemas": qtd, "flake8_por_mil_linhas": round(qtd / kloc, 1),
            "pylint_nota": float(m.group(1)) if m else None,
            "documentados_pct": porcentagem(documentacao_python(lista))}


def medir_c(raiz, lista):
    """Mede o código C/C++ com o cppcheck.

    Args:
        raiz: Pasta do repositório.
        lista: Arquivos C/C++ encontrados.

    Returns:
        Dicionário com arquivos, linhas, quantidade de erros e avisos, sugestões
        de estilo, até cinco exemplos e a porcentagem de funções documentadas.
    """
    cppcheck = shutil.which("cppcheck")
    contagem = documentacao_c(lista)
    documentadas = porcentagem(contagem)
    if not cppcheck:
        return {"arquivos": len(lista), "linhas": linhas(lista), "cppcheck": "não instalado",
                "documentadas_pct": documentadas, "documentadas_no_cabecalho": sorted(contagem[2]),
                "cppcheck_erros": []}
    lista_txt = Path(os.environ.get("RUNNER_TEMP", raiz)) / "lara-arquivos-c.txt"
    lista_txt.write_text("\n".join(str(a) for a in lista), encoding="utf-8")
    saida = rodar([cppcheck, "--enable=warning,style,performance,portability", "--quiet", "-j", "4", "--max-configs=1",
                   "--template={severity}|{file}:{line}|{message}", f"--file-list={lista_txt}"]) or ""
    lista_txt.unlink(missing_ok=True)
    achados = [ln.split("|", 2) for ln in saida.splitlines() if ln.count("|") >= 2]
    graves = [f"{relativo(a[1], raiz)}: {a[2]}" for a in achados if a[0] in ("error", "warning")]
    erros = [relativo(a[1], raiz) + ": " + a[2] for a in achados if a[0] == "error"]
    return {"arquivos": len(lista), "linhas": linhas(lista), "cppcheck_erros_avisos": len(graves),
            "cppcheck_estilo": sum(1 for a in achados if a[0] in ("style", "performance", "portability")),
            "exemplos": graves[:5], "documentadas_pct": documentadas,
            "documentadas_no_cabecalho": sorted(contagem[2]), "cppcheck_erros": erros}


def erros_c_no_codigo_novo(c, mudancas):
    """Filtra os erros do cppcheck que caem em linhas novas ou alteradas.

    Args:
        c: Resultado de ``medir_c``.
        mudancas: Resultado de ``linhas_alteradas``.

    Returns:
        Lista de mensagens ``arquivo:linha: erro``.
    """
    alteradas = mudancas[0]
    novos_erros = []
    for erro in c.get("cppcheck_erros", []):
        m = re.match(r"(.+):(\d+): ", erro)
        if m and int(m.group(2)) in alteradas.get(m.group(1), set()):
            novos_erros.append(erro)
    return novos_erros


def formatar_pct(valor):
    """Mostra a porcentagem com o símbolo de atendido (80% ou mais) ou de atenção."""
    if valor is None:
        return "—"
    return f"{'✅' if valor >= 80 else '⚠️'} {valor}%"


def tabela(py, c, novo):
    """Monta as linhas da tabela de medidas do resumo.

    Args:
        py: Resultado de ``medir_python`` ou ``None``.
        c: Resultado de ``medir_c`` ou ``None``.
        novo: Resultado do código novo ou ``None`` sem base de comparação.

    Returns:
        Lista de linhas em Markdown.
    """
    linhas_md = ["| Linguagem | Medida | Resultado | O que significa |", "|---|---|---|---|"]
    if py:
        graves = py["erros_que_impedem_rodar"]
        nota = py["pylint_nota"]
        linhas_md += [
            f"| Python | Erros que impedem o código de rodar | {'❌ ' + str(len(graves)) if graves else '✅ 0'} "
            "| sintaxe inválida ou nome inexistente: **bloqueia** |",
        ]
        if py.get("python2"):
            linhas_md.append(f"| Python | Arquivos em Python 2 (legado) | ℹ️ {len(py['python2'])} | permitido; declare "
                             "a versão na seção 'Ambiente testado' do README (item 15 do checklist) |")
        linhas_md += [
            f"| Python | Nota do pylint (0 a 10) | {nota if nota is not None else '—'} "
            f"| {'boa' if (nota or 0) >= 7 else 'pode melhorar'}; referência do LARA: 7 ou mais |",
            f"| Python | Avisos de estilo (Flake8) | {py['flake8_por_mil_linhas']} por mil linhas "
            "| quanto menor, mais fácil de ler |",
            f"| Python | Arquivos e funções com explicação (docstring) | {formatar_pct(py.get('documentados_pct'))} "
            "| no repositório inteiro; meta do LARA: 80% ou mais |",
        ]
    if c:
        if isinstance(c.get("cppcheck"), str):
            linhas_md.append("| C/C++ | cppcheck | não instalado | — |")
        else:
            linhas_md += [
                f"| C/C++ | Possíveis erros (cppcheck) | {'⚠️ ' if c['cppcheck_erros_avisos'] else '✅ '}"
                f"{c['cppcheck_erros_avisos']} | no código antigo, só avisa; no novo, erro grave bloqueia |",
                f"| C/C++ | Sugestões de estilo | {c['cppcheck_estilo']} | melhorias opcionais |",
            ]
        if c.get("documentadas_pct") is not None:
            linhas_md += [
                f"| C/C++ | Funções com explicação (Doxygen) | {formatar_pct(c['documentadas_pct'])} "
                "| no repositório inteiro, contagem aproximada; meta do LARA: 80% ou mais |",
            ]
    if novo is not None:
        linhas_md += [
            f"| Código novo | Funções, classes e arquivos novos sem explicação "
            f"| {'❌ ' + str(len(novo['sem_explicacao'])) if novo['sem_explicacao'] else '✅ 0'} | **bloqueia** |",
        ]
        if c:
            linhas_md.append(f"| Código novo | Erros graves do cppcheck "
                             f"| {'❌ ' + str(len(novo['erros_cppcheck'])) if novo['erros_cppcheck'] else '✅ 0'} "
                             "| **bloqueia** |")
    return linhas_md


def resumo(res):
    """Monta a tabela em Markdown que aparece na página da execução.

    Args:
        res: Resultados de ``medir_python``, ``medir_c`` e, quando há base de
            comparação, ``codigo_novo``.

    Returns:
        Par ``(texto, aprovado)``; aprovado é falso se houver erro que impede rodar
        ou se o código novo ou alterado tiver algo a corrigir.
    """
    linhas_md = ["## Qualidade do código", ""]
    py, c, novo = res.get("python"), res.get("c_cpp"), res.get("codigo_novo")
    if not py and not c:
        return "\n".join(linhas_md + ["Nenhum código Python ou C/C++ encontrado. Nada a medir."]), True
    graves = py["erros_que_impedem_rodar"] if py else []
    pendencias_novas = (novo["sem_explicacao"] + novo["erros_cppcheck"]) if novo else []
    bloqueia = bool(graves or pendencias_novas)
    linhas_md += ["**Aprovado** ✅" if not bloqueia else "**Há o que corrigir antes de juntar** ❌", ""]
    if novo is None:
        linhas_md += ["Sem base de comparação (primeiro envio ou execução agendada): o código novo não foi "
                      "separado do antigo, então só os erros que impedem rodar bloqueiam.", ""]
    else:
        linhas_md += [f"**Código novo ou alterado:** {novo['arquivos']} arquivo(s) de código. Nele, toda função "
                      "nova ou mexida precisa de explicação, e erro grave do cppcheck bloqueia. O código antigo "
                      "só é medido.", ""]
    linhas_md += tabela(py, c, novo)
    if graves or pendencias_novas:
        linhas_md += ["", "### Corrija antes de juntar", ""]
        linhas_md += [f"- `{g}`" for g in (graves + pendencias_novas)[:15]]
        if novo and novo["sem_explicacao"]:
            linhas_md += ["", "Como explicar: em Python, uma docstring logo abaixo do `def` (`\"\"\"Lê o sensor e "
                              "devolve a temperatura em °C.\"\"\"`); em C/C++, um bloco `/** ... */` logo acima da "
                              "função. Exemplos no guia de contribuição. Também dá para pedir a uma IA com o prompt "
                              "`prompts/comentarios.md` do LARA."]
    if c and c.get("exemplos"):
        linhas_md += ["", "### Vale conferir (C/C++)", ""] + [f"- `{g}`" for g in c["exemplos"]]
    linhas_md += ["", "Para ver os detalhes no seu computador: `pip install flake8 pylint` e rode `flake8 .` e "
                      "`pylint --recursive=y .` na pasta do projeto."]
    return "\n".join(linhas_md), not bloqueia


def anotar(res):
    """Marca cada problema que bloqueia na linha do código, no formato de anotação do GitHub Actions.

    As anotações aparecem no resumo da execução e na aba de arquivos do pull request, ao lado da linha.

    Args:
        res: Resultados de ``medir_python``, ``medir_c`` e ``codigo_novo``.
    """
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    novo = res.get("codigo_novo") or {}
    problemas = ((res.get("python") or {}).get("erros_que_impedem_rodar", []) + novo.get("sem_explicacao", [])
                 + novo.get("erros_cppcheck", []))
    for problema in problemas[:10]:
        m = re.match(r"(.+?):(\d+):\s*(.*)", problema)
        if m:
            texto = m.group(3).replace("%", "%25")
            print(f"::error file={m.group(1)},line={m.group(2)},title=LARA: corrija antes de juntar::{texto}")


def main():
    """Lê os argumentos, mede o código, mostra o resumo e define o código de saída."""
    p = argparse.ArgumentParser(description="Mede a qualidade do código Python e C/C++ de um repositório.")
    p.add_argument("pasta", nargs="?", default=".")
    p.add_argument("--json")
    p.add_argument("--base", default="", help="commit de comparação; separa o código novo do antigo")
    p.add_argument("--nao-bloquear", action="store_true")
    a = p.parse_args()
    # O console do Windows não usa UTF-8 por padrão e quebraria ao mostrar ✅ e ❌.
    sys.stdout.reconfigure(encoding="utf-8")
    raiz = Path(a.pasta).resolve()
    res = {}
    py, c = arquivos(raiz, EXT_PY), arquivos(raiz, EXT_C)
    if py:
        res["python"] = medir_python(raiz, py)
    if c:
        res["c_cpp"] = medir_c(raiz, c)
    mudancas = linhas_alteradas(raiz, a.base)
    if mudancas is not None and (py or c):
        documentadas_h = set(res.get("c_cpp", {}).get("documentadas_no_cabecalho", []))
        res["codigo_novo"] = {
            "base": a.base,
            "arquivos": sum(1 for rel in mudancas[0] if rel.lower().endswith(EXT_PY + EXT_C)),
            "sem_explicacao": faltas_no_codigo_novo(raiz, mudancas, documentadas_h),
            "erros_cppcheck": erros_c_no_codigo_novo(res["c_cpp"], mudancas) if c else [],
        }
    texto, aprovado = resumo(res)
    print(texto)
    anotar(res)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write("\n" + texto + "\n")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
    sys.exit(0 if aprovado or a.nao_bloquear else 1)


if __name__ == "__main__":
    main()
