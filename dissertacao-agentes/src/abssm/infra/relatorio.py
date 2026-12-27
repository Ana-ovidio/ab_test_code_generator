"""Tabela de máquina e tempo de execução (docs/execucao.md), gerada dos manifestos das etapas."""
from pathlib import Path

from abssm.infra.es import le_json


def manifestos(pastas):
    """Manifestos encontrados nas pastas de resultados, em ordem de início."""
    encontrados = []
    for pasta in pastas:
        for caminho in sorted(Path(pasta).glob("*/*/manifesto.json")):
            encontrados.append(le_json(caminho))
    return sorted(encontrados, key=_inicio)


def _inicio(manifesto):
    return manifesto["inicio"]     # ordem da chamada mais recente de cada etapa


def _duracao(segundos):
    horas, resto = divmod(int(round(segundos)), 3600)
    minutos, seg = divmod(resto, 60)
    return f"{horas} h {minutos:02d} min {seg:02d} s" if horas else f"{minutos} min {seg:02d} s"


def _celula(texto):
    """Texto seguro para uma célula de tabela em Markdown (sem barra vertical nem quebra de linha)."""
    return str(texto).replace("|", "/").replace("\n", " ")


def tempo_total(manifesto):
    """Início, duração total em segundos e número de retomadas de uma etapa.

    Em execução retomada, o início é o da primeira chamada e a duração soma as chamadas anteriores
    (campos inicio_da_primeira_execucao, duracao_acumulada_segundos e retomadas do manifesto). Manifestos
    gravados antes de esses campos existirem só têm o início e a duração da própria chamada.
    """
    return (manifesto.get("inicio_da_primeira_execucao") or manifesto["inicio"],
            manifesto.get("duracao_acumulada_segundos", manifesto["duracao_segundos"]),
            manifesto.get("retomadas", 0))


def _observacoes(manifesto):
    """Coluna de observações: retomadas (com a duração do último trecho) e as observações da etapa."""
    _, _, retomadas = tempo_total(manifesto)
    notas = []
    if retomadas:
        notas.append(f"execução retomada {retomadas} vez(es): a duração soma todos os trechos (o último, iniciado "
                     f"em {manifesto['inicio']}, levou {_duracao(manifesto['duracao_segundos'])})")
    notas += list(manifesto.get("observacoes", []))
    return _celula("; ".join(notas)) if notas else ""


def tabela_de_execucao(lista):
    """Texto de docs/execucao.md: uma linha por etapa executada, com máquina, réplicas, sementes e tempo.

    A duração é a total da etapa (tempo_total): em execução retomada, soma os trechos anteriores, e a coluna
    de observações diz que houve retomada.
    """
    linhas = ["# Máquina e tempo de execução", "",
              "Gerado por `python -m abssm execucao` a partir dos manifestos (`manifesto.json`) de cada etapa.",
              "Só as linhas do perfil `completo` descrevem as execuções cujos números são os da dissertação.",
              "Em execução retomada, o início é o da primeira chamada e a duração soma todos os trechos; o tempo de "
              "um trecho encerrado à força depois do último resultado parcial gravado não é contado.", ""]
    if not lista:
        return "\n".join(linhas + ["Nenhum manifesto encontrado: rode as etapas antes de gerar esta tabela.", ""])
    linhas += ["| Parte | Etapa | Perfil | Situação | Início | Fim | Duração | Réplicas | Sementes | Processos | "
               "Observações |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in lista:
        replicas = "; ".join(f"{k} = {v}" for k, v in m["replicas"].items()) or "sem sorteio"
        sementes = "; ".join(f"{k} = {v}" for k, v in m["sementes"].items()) or "sem sorteio"
        inicio, segundos, _ = tempo_total(m)
        linhas.append(f"| {m['parte']} | {m['etapa']} | {m['perfil']} | {_celula(m['situacao'])} | {inicio} | "
                      f"{m['fim']} | {_duracao(segundos)} | {replicas} | {sementes} | "
                      f"{m['argumentos'].get('processos', '')} | {_observacoes(m)} |")
    maquinas = {}
    for m in lista:
        maq = m["maquina"]
        chave = (maq["processador"], maq["nucleos"], maq["memoria_gb"], maq["sistema"], maq["python"],
                 tuple(sorted(maq["pacotes"].items())))
        maquinas.setdefault(chave, []).append(f"{m['parte']}/{m['etapa']} ({m['perfil']})")
    linhas += ["", "## Máquinas", "", "| Processador | Núcleos | Memória (GB) | Sistema | Python | Pacotes | Etapas |",
               "|---|---|---|---|---|---|---|"]
    for (processador, nucleos, memoria, sistema, python, pacotes), etapas in maquinas.items():
        linhas.append(f"| {processador} | {nucleos} | {memoria} | {sistema} | {python} | "
                      f"{', '.join(f'{nome} {versao}' for nome, versao in pacotes)} | {', '.join(etapas)} |")
    return "\n".join(linhas) + "\n"
