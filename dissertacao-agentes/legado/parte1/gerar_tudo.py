"""Gera as figuras e tabelas do Capítulo 1.

python3 gerar_tudo.py             usa os resultados da simulação que estão na pasta (segundos)
python3 gerar_tudo.py --simular   refaz antes o estudo de simulação e sobrescreve os CSV (demorado)
"""
import os
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AMB = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
programas = ["exemplos_numericos.py", "exemplo_kalman.py", "figuras_cap1.py", "tabelas_cap1.py"]
if "--simular" in sys.argv[1:]:
    programas.insert(0, "sim_cap1.py")
for p in programas:
    print(f"\n########## {p}", flush=True)
    subprocess.run([sys.executable, p], cwd=AQUI, env=AMB, check=True)
