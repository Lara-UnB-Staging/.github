"""Mede a qualidade do código Python e C/C++ de um repositório.

Python: Flake8 (erros que impedem rodar e avisos de estilo), pylint (nota de 0 a 10) e a
porcentagem de arquivos e funções com docstring.
C/C++: cppcheck (possíveis erros e sugestões de estilo) e a porcentagem de funções com
comentário Doxygen (``/** ... */`` ou ``///``) logo acima. Só **bloqueia** quando há
erro que impede o Python de rodar; o resto apenas informa, porque a maior parte dos
alunos do LARA não é da área de software (rigor ponderado, ver POLITICA.md).

Uso::

    python qualidade_codigo.py . --json codigo.json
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


def documentacao_c(lista):
    """Conta quantas funções C/C++ têm comentário Doxygen.

    Vale o comentário acima da definição (``.c``/``.cpp``) ou acima da declaração no
    cabeçalho (``.h``), que é onde o Doxygen recomenda documentar. A detecção é
    aproximada (por padrão de texto, sem compilar), o que basta para acompanhar a
    evolução de um repositório ao longo do tempo.

    Args:
        lista: Arquivos C/C++ encontrados.

    Returns:
        Par ``(documentadas, total)``.
    """
    definicoes, documentadas_no_cabecalho = [], set()
    for arquivo in lista:
        try:
            texto = Path(arquivo).read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, atual in enumerate(texto):
            definicao = FUNCAO_C.match(atual)
            declaracao = DECLARACAO_C.match(atual)
            if definicao and definicao.group(1).split("::")[-1] not in NAO_FUNCAO_C:
                definicoes.append((definicao.group(1), tem_doxygen_acima(texto, i)))
            elif declaracao and tem_doxygen_acima(texto, i):
                documentadas_no_cabecalho.add(declaracao.group(1))
    documentadas = sum(1 for nome, acima in definicoes if acima or nome in documentadas_no_cabecalho)
    return documentadas, len(definicoes)


def porcentagem(par):
    """Converte ``(parte, total)`` em porcentagem inteira, ou ``None`` se o total for zero."""
    return round(100 * par[0] / par[1]) if par[1] else None


def medir_python(raiz, lista):
    """Mede o código Python com Flake8 e pylint.

    Args:
        raiz: Pasta do repositório.
        lista: Arquivos ``.py`` encontrados.

    Returns:
        Dicionário com arquivos, linhas, erros que impedem rodar, problemas do
        Flake8 (total e por mil linhas), a nota do pylint e a porcentagem de
        arquivos, classes e funções com docstring.
    """
    graves = rodar([sys.executable, "-m", "flake8", "--select=E9,F63,F7,F82", "--exclude", exclusoes(),
                    "--format=%(path)s:%(row)d: %(text)s", str(raiz)]) or ""
    graves = [relativo(ln, raiz) for ln in graves.splitlines() if ln.strip()]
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
            "flake8_problemas": qtd, "flake8_por_mil_linhas": round(qtd / kloc, 1),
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
    documentadas = porcentagem(documentacao_c(lista))
    if not cppcheck:
        return {"arquivos": len(lista), "linhas": linhas(lista), "cppcheck": "não instalado",
                "documentadas_pct": documentadas}
    lista_txt = Path(os.environ.get("RUNNER_TEMP", raiz)) / "lara-arquivos-c.txt"
    lista_txt.write_text("\n".join(str(a) for a in lista), encoding="utf-8")
    saida = rodar([cppcheck, "--enable=warning,style,performance,portability", "--quiet", "-j", "4", "--max-configs=1",
                   "--template={severity}|{file}:{line}|{message}", f"--file-list={lista_txt}"]) or ""
    lista_txt.unlink(missing_ok=True)
    achados = [ln.split("|", 2) for ln in saida.splitlines() if ln.count("|") >= 2]
    graves = [f"{relativo(a[1], raiz)}: {a[2]}" for a in achados if a[0] in ("error", "warning")]
    return {"arquivos": len(lista), "linhas": linhas(lista), "cppcheck_erros_avisos": len(graves),
            "cppcheck_estilo": sum(1 for a in achados if a[0] in ("style", "performance", "portability")),
            "exemplos": graves[:5], "documentadas_pct": documentadas}


def formatar_pct(valor):
    """Mostra a porcentagem com o símbolo de atendido (80% ou mais) ou de atenção."""
    if valor is None:
        return "—"
    return f"{'✅' if valor >= 80 else '⚠️'} {valor}%"


def resumo(res):
    """Monta a tabela em Markdown que aparece na página da execução.

    Args:
        res: Resultados de ``medir_python`` e ``medir_c``.

    Returns:
        Par ``(texto, aprovado)``; aprovado é falso se houver erro que impede rodar.
    """
    linhas_md = ["## Qualidade do código", ""]
    py, c = res.get("python"), res.get("c_cpp")
    if not py and not c:
        return "\n".join(linhas_md + ["Nenhum código Python ou C/C++ encontrado. Nada a medir."]), True
    bloqueia = False
    linhas_md += ["| Linguagem | Medida | Resultado | O que significa |", "|---|---|---|---|"]
    if py:
        graves = py["erros_que_impedem_rodar"]
        bloqueia = bool(graves)
        nota = py["pylint_nota"]
        linhas_md += [
            f"| Python | Erros que impedem o código de rodar | {'❌ ' + str(len(graves)) if graves else '✅ 0'} "
            "| sintaxe inválida ou nome inexistente: **bloqueia** |",
            f"| Python | Nota do pylint (0 a 10) | {nota if nota is not None else '—'} "
            f"| {'boa' if (nota or 0) >= 7 else 'pode melhorar'}; referência do LARA: 7 ou mais |",
            f"| Python | Avisos de estilo (Flake8) | {py['flake8_por_mil_linhas']} por mil linhas "
            "| quanto menor, mais fácil de ler |",
            f"| Python | Arquivos e funções com explicação (docstring) | {formatar_pct(py.get('documentados_pct'))} "
            "| quem continuar o projeto entende sem perguntar; meta do LARA: 80% ou mais |",
        ]
    if c:
        if isinstance(c.get("cppcheck"), str):
            linhas_md.append("| C/C++ | cppcheck | não instalado | — |")
        else:
            linhas_md += [
                f"| C/C++ | Possíveis erros (cppcheck) | {'⚠️ ' if c['cppcheck_erros_avisos'] else '✅ '}"
                f"{c['cppcheck_erros_avisos']} | vale conferir cada um; não bloqueia |",
                f"| C/C++ | Sugestões de estilo | {c['cppcheck_estilo']} | melhorias opcionais |",
            ]
        if c.get("documentadas_pct") is not None:
            linhas_md += [
                f"| C/C++ | Funções com explicação (Doxygen) | {formatar_pct(c['documentadas_pct'])} "
                "| contagem aproximada; meta do LARA: 80% ou mais |",
            ]
    if py and py["erros_que_impedem_rodar"]:
        linhas_md += ["", "### Corrija antes de juntar", ""] + [f"- `{g}`" for g in py["erros_que_impedem_rodar"][:10]]
    if c and c.get("exemplos"):
        linhas_md += ["", "### Vale conferir (C/C++)", ""] + [f"- `{g}`" for g in c["exemplos"]]
    linhas_md += ["", "Para ver os detalhes no seu computador: `pip install flake8 pylint` e rode `flake8 .` e "
                      "`pylint --recursive=y .` na pasta do projeto."]
    return "\n".join(linhas_md), not bloqueia


def main():
    """Lê os argumentos, mede o código, mostra o resumo e define o código de saída."""
    p = argparse.ArgumentParser(description="Mede a qualidade do código Python e C/C++ de um repositório.")
    p.add_argument("pasta", nargs="?", default=".")
    p.add_argument("--json")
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
    texto, aprovado = resumo(res)
    print(texto)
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
