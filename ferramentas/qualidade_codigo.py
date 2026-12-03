import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

IGNORAR = {".git", ".lara-ferramentas", "node_modules", "build", "install", "log", "venv", ".venv", "__pycache__", "devel", "third_party",
           "thirdparty", "vendor", "external", "dependencies", "deps", "submodules"}
EXT_PY = (".py",)
EXT_C = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".ino")


def arquivos(raiz, exts):
    achados = []
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s.lower() not in IGNORAR]
        achados += [Path(pasta) / n for n in nomes if n.lower().endswith(exts)]
    return achados


def linhas(lista):
    total = 0
    for a in lista:
        try:
            with open(a, encoding="utf-8", errors="replace") as f:
                total += sum(1 for ln in f if ln.strip())
        except OSError:
            pass
    return total


def rodar(cmd, limite=900):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limite)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    return r.stdout + r.stderr


def relativo(texto, raiz):
    return texto.replace(str(raiz) + os.sep, "").replace(str(raiz) + "/", "").replace("\\", "/")


def exclusoes():
    return ",".join(sorted(IGNORAR))


def medir_python(raiz, lista):
    graves = rodar([sys.executable, "-m", "flake8", "--select=E9,F63,F7,F82", "--exclude", exclusoes(),
                    "--format=%(path)s:%(row)d: %(text)s", str(raiz)]) or ""
    graves = [relativo(ln, raiz) for ln in graves.splitlines() if ln.strip()]
    estilo = rodar([sys.executable, "-m", "flake8", "--count", "--exit-zero", "--max-line-length=120",
                    "--exclude", exclusoes(), str(raiz)]) or ""
    ultima = estilo.strip().splitlines()[-1:] or ["0"]
    qtd = int(ultima[0]) if ultima[0].strip().isdigit() else 0
    pyl = rodar([sys.executable, "-m", "pylint", "--exit-zero", "--disable=import-error", "--recursive=y",
                 "--ignore=" + exclusoes(), str(raiz)]) or ""
    m = re.search(r"rated at (-?[\d.]+)/10", pyl)
    kloc = max(linhas(lista), 1) / 1000
    return {"arquivos": len(lista), "linhas": linhas(lista), "erros_que_impedem_rodar": graves,
            "flake8_problemas": qtd, "flake8_por_mil_linhas": round(qtd / kloc, 1),
            "pylint_nota": float(m.group(1)) if m else None}


def medir_c(raiz, lista):
    cppcheck = shutil.which("cppcheck")
    if not cppcheck:
        return {"arquivos": len(lista), "linhas": linhas(lista), "cppcheck": "não instalado"}
    lista_txt = Path(os.environ.get("RUNNER_TEMP", raiz)) / "lara-arquivos-c.txt"
    lista_txt.write_text("\n".join(str(a) for a in lista), encoding="utf-8")
    saida = rodar([cppcheck, "--enable=warning,style,performance,portability", "--quiet", "-j", "4", "--max-configs=1",
                   "--template={severity}|{file}:{line}|{message}", f"--file-list={lista_txt}"]) or ""
    lista_txt.unlink(missing_ok=True)
    achados = [ln.split("|", 2) for ln in saida.splitlines() if ln.count("|") >= 2]
    graves = [f"{relativo(a[1], raiz)}: {a[2]}" for a in achados if a[0] in ("error", "warning")]
    return {"arquivos": len(lista), "linhas": linhas(lista), "cppcheck_erros_avisos": len(graves),
            "cppcheck_estilo": sum(1 for a in achados if a[0] in ("style", "performance", "portability")),
            "exemplos": graves[:5]}


def resumo(res):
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
            f"| Python | Erros que impedem o código de rodar | {'❌ ' + str(len(graves)) if graves else '✅ 0'} | sintaxe inválida ou nome inexistente: **bloqueia** |",
            f"| Python | Nota do pylint (0 a 10) | {nota if nota is not None else '—'} | {'boa' if (nota or 0) >= 7 else 'pode melhorar'}; referência do LARA: 7 ou mais |",
            f"| Python | Avisos de estilo (Flake8) | {py['flake8_por_mil_linhas']} por mil linhas | quanto menor, mais fácil de ler |",
        ]
    if c:
        if isinstance(c.get("cppcheck"), str):
            linhas_md.append("| C/C++ | cppcheck | não instalado | — |")
        else:
            linhas_md += [
                f"| C/C++ | Possíveis erros (cppcheck) | {'⚠️ ' if c['cppcheck_erros_avisos'] else '✅ '}{c['cppcheck_erros_avisos']} | vale conferir cada um; não bloqueia |",
                f"| C/C++ | Sugestões de estilo | {c['cppcheck_estilo']} | melhorias opcionais |",
            ]
    if py and py["erros_que_impedem_rodar"]:
        linhas_md += ["", "### Corrija antes de juntar", ""] + [f"- `{g}`" for g in py["erros_que_impedem_rodar"][:10]]
    if c and c.get("exemplos"):
        linhas_md += ["", "### Vale conferir (C/C++)", ""] + [f"- `{g}`" for g in c["exemplos"]]
    linhas_md += ["", "Para ver os detalhes no seu computador: `pip install flake8 pylint` e rode `flake8 .` e "
                      "`pylint --recursive=y .` na pasta do projeto."]
    return "\n".join(linhas_md), not bloqueia


def main():
    p = argparse.ArgumentParser(description="Mede a qualidade do código Python e C/C++ de um repositório.")
    p.add_argument("pasta", nargs="?", default=".")
    p.add_argument("--json")
    p.add_argument("--nao-bloquear", action="store_true")
    a = p.parse_args()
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
