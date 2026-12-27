# -*- coding: utf-8 -*-
"""ambiente.py -- descreve a máquina e os pacotes, para a tabela de execução da dissertação.

Grava um JSON com sistema, processador, núcleos, memória, versão do Python e dos pacotes
numéricos. Não grava nome de usuário; o nome da máquina só entra com --com-nome.

Uso: python ferramentas/ambiente.py [--saida fluxo/ambiente.json] [--com-nome]
"""
import argparse
import datetime
import os
import platform
import subprocess
import sys
from importlib import metadata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _comum import RAIZ, relativo, grava_json

PACOTES = ("numpy", "scipy", "matplotlib", "pandas", "statsmodels", "pyarrow", "pytest")


def _comando(args):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def processador():
    so = platform.system()
    if so == "Linux":
        try:
            for linha in open("/proc/cpuinfo", encoding="utf-8"):
                if linha.lower().startswith("model name"):
                    return linha.split(":", 1)[1].strip()
        except OSError:
            pass
    if so == "Darwin":
        return _comando(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor()
    return platform.processor() or platform.machine()


def memoria_gb():
    so = platform.system()
    try:
        if so == "Linux":
            for linha in open("/proc/meminfo", encoding="utf-8"):
                if linha.startswith("MemTotal"):
                    return round(int(linha.split()[1]) / 1024 ** 2, 1)
        if so == "Darwin":
            return round(int(_comando(["sysctl", "-n", "hw.memsize"])) / 1024 ** 3, 1)
        if so == "Windows":
            import ctypes

            class Estado(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [
                    (n, ctypes.c_ulonglong) for n in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile",
                                                      "ullAvailPageFile", "ullTotalVirtual", "ullAvailVirtual",
                                                      "sullAvailExtendedVirtual")]
            est = Estado()
            est.dwLength = ctypes.sizeof(Estado)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(est))
            return round(est.ullTotalPhys / 1024 ** 3, 1)
    except (OSError, ValueError, AttributeError):
        pass
    return None


def descreve(com_nome=False):
    versoes = {}
    for p in PACOTES:
        try:
            versoes[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pass
    d = dict(coletado_em=datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
             sistema=f"{platform.system()} {platform.release()}", arquitetura=platform.machine(),
             processador=processador(), nucleos=os.cpu_count(), memoria_gb=memoria_gb(),
             python=platform.python_version(), pacotes=versoes)
    if com_nome:
        d["maquina"] = platform.node()
    return d


def main():
    ap = argparse.ArgumentParser(description="Descreve a máquina e os pacotes instalados.")
    ap.add_argument("--saida", default="fluxo/ambiente.json")
    ap.add_argument("--com-nome", action="store_true", help="inclui o nome da máquina")
    a = ap.parse_args()
    d = descreve(a.com_nome)
    saida = Path(a.saida) if Path(a.saida).is_absolute() else RAIZ / a.saida
    grava_json(saida, d)
    print(f"ambiente gravado em {relativo(saida)}: {d['processador']}, {d['nucleos']} núcleos, "
          f"{d['memoria_gb']} GB, Python {d['python']}, " + ", ".join(f"{k} {v}" for k, v in d["pacotes"].items()))


if __name__ == "__main__":
    main()
