"""Traduz o resultado do Qlty (``qlty smells`` e ``qlty metrics``) para um resumo em português.

O Qlty é o sucessor aberto do Code Climate. Aqui ele aponta trechos difíceis de
manter: funções muito complexas, código duplicado, muitos parâmetros ou retornos.
O resultado só **informa**, nunca bloqueia (rigor ponderado, ver POLITICA.md).

Uso::

    python qlty_resumo.py smells.sarif --metricas metricas.txt --json qlty.json
"""

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

NOMES = {
    "function-complexity": "Função complexa demais",
    "file-complexity": "Arquivo complexo demais",
    "similar-code": "Código parecido repetido",
    "identical-code": "Código idêntico repetido",
    "function-parameters": "Função com parâmetros demais",
    "return-statements": "Função com muitos pontos de saída",
    "nested-control-flow": "Muitos blocos um dentro do outro",
    "boolean-logic": "Condição lógica complicada",
}


def ler_sarif(caminho):
    """Lê o SARIF do ``qlty smells`` e devolve cada achado.

    Args:
        caminho: Arquivo SARIF gerado pelo Qlty.

    Returns:
        Lista de pares ``(regra, arquivo)``. Vazia se o arquivo não existir ou
        não for um SARIF válido.
    """
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    achados = []
    for execucao in dados.get("runs", []):
        for resultado in execucao.get("results", []):
            regra = (resultado.get("ruleId") or "outro").split(":")[-1]
            locais = resultado.get("locations") or [{}]
            arquivo = (locais[0].get("physicalLocation", {}).get("artifactLocation", {}).get("uri", "?"))
            achados.append((regra, arquivo))
    return achados


def resumo(achados, metricas):
    """Monta o resumo em Markdown que aparece na página da execução.

    Args:
        achados: Lista devolvida por ``ler_sarif``.
        metricas: Texto da saída do ``qlty metrics``, ou ``""``.

    Returns:
        O texto em Markdown.
    """
    linhas = ["## Manutenibilidade (Qlty)", ""]
    if not achados:
        linhas.append("✅ Nenhum trecho difícil de manter encontrado.")
    else:
        linhas += [f"**{len(achados)} trecho(s)** que podem dificultar a vida de quem continuar o projeto "
                   "(informativo, não bloqueia):", "", "| Tipo | Quantidade |", "|---|---|"]
        for regra, qtd in Counter(r for r, _ in achados).most_common():
            linhas.append(f"| {NOMES.get(regra, regra)} | {qtd} |")
        linhas += ["", "Arquivos com mais apontamentos: "
                   + ", ".join(f"`{a}` ({q})" for a, q in Counter(a for _, a in achados).most_common(5))]
    if metricas.strip():
        linhas += ["", "<details><summary>Métricas dos 10 arquivos mais complexos "
                   "(linhas, funções, complexidade)</summary>", "",
                   "```", metricas.strip(), "```", "", "</details>"]
    linhas += ["", "Para ver no seu computador: instale o Qlty (https://docs.qlty.sh/cli/quickstart) e rode "
                   "`qlty smells --all` na pasta do projeto."]
    return "\n".join(linhas)


def main():
    """Lê os arquivos do Qlty, mostra o resumo e grava o JSON."""
    p = argparse.ArgumentParser(description="Resume o resultado do Qlty em português.")
    p.add_argument("sarif")
    p.add_argument("--metricas", default="")
    p.add_argument("--json")
    a = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    achados = ler_sarif(a.sarif)
    metricas = Path(a.metricas).read_text(encoding="utf-8", errors="replace") if a.metricas and \
        Path(a.metricas).is_file() else ""
    # Tira as cores do terminal e as linhas de progresso, que não fazem sentido na página.
    metricas = "\n".join(ln.rstrip() for ln in re.sub(r"\x1b\[[0-9;]*m", "", metricas).splitlines()
                         if ln.strip() and not re.match(r"\s*\[\d/\d\]", ln))
    texto = resumo(achados, metricas)
    print(texto)
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as f:
            f.write("\n" + texto + "\n")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"total": len(achados), "por_tipo": dict(Counter(r for r, _ in achados)),
                       "por_arquivo": dict(Counter(f for _, f in achados))}, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
