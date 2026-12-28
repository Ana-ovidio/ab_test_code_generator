"""PRG1-03: filtro de Kalman com duas observações por período (médias do controle e do tratamento).

Migrado de legado/parte1/kf.c. Há dois núcleos que fazem a mesma conta:

- "c": o próprio kf.c (cópia idêntica em src/abssm/parte1/kf.c), compilado na primeira chamada com o
  compilador e as opções de configs/parte1.toml [filtro] (legado/parte1/sim_cap1.py:8-15). É o que o texto
  afirma ter sido usado (contexto/dissertacao_AnaOvidio.txt:2390).
- "numpy": filtra_duas_series, abaixo, com as mesmas operações na mesma ordem, sem compilador.

Não se reutiliza abssm.nucleo.kalman.filtra (Parte 3) porque a conta difere da de kf.c: aquela simetriza a
covariância a cada período, omite a constante 2 log(2 pi) e devolve outro valor quando o determinante é
inválido (src/abssm/nucleo/kalman.py:20, 72, 78).
"""
import ctypes
import hashlib
import logging
import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from abssm.infra.configuracao import ErroDeConfiguracao

_registro = logging.getLogger(__name__)

FONTE_EM_C = Path(__file__).with_name("kf.c")
DIMENSAO_MAXIMA_DO_ESTADO = 12                    # MX de kf.c (legado/parte1/kf.c:3)
VARIAVEL_DA_PASTA_DE_COMPILACAO = "ABSSM_PASTA_DE_COMPILACAO"
_bibliotecas_carregadas = {}                      # uma biblioteca carregada por processo e por configuração


def filtra_duas_series(medias, variancias_das_medias, transicao, cov_choques, observacao, variancia_inicial,
                       periodos_fora_da_verossimilhanca):
    """Filtro de Kalman de duas séries; devolve (log-verossimilhança, estado e covariância filtrados finais).

    Implementa a predição (2.26), a correção (2.27) e a log-verossimilhança (2.28), com as escolhas de kf.c:
    estado inicial nulo e covariância inicial variancia_inicial * I em todos os estados (kf.c:7-8); predição
    em todos os períodos menos o primeiro (kf.c:10-15); inversa de F_t (2 x 2) em forma fechada (kf.c:20-22);
    covariância corrigida na forma de Joseph, (I - KC) P (I - KC)' + K H K' (kf.c:25-28), igual a (I - KC) P de
    (2.27) em aritmética exata; termo de (2.28) somado só nos períodos de índice (a partir de zero) maior ou
    igual a periodos_fora_da_verossimilhanca (kf.c:29). Se det F_t não é positivo, devolve -infinito (kf.c:21).

    medias: (n_periodos, 2), médias do controle e do tratamento; variancias_das_medias: (n_periodos, 2),
    diagonal de H_t da equação (2.25); transicao, cov_choques: (m, m), esta já na dimensão do estado (R Q R');
    observacao: (2, m), matriz C da equação (2.24).
    """
    dimensao = len(transicao)
    estado = np.zeros(dimensao)
    cov_estado = np.eye(dimensao) * variancia_inicial
    identidade = np.eye(dimensao)
    log_verossimilhanca = 0.0
    for t in range(len(medias)):
        if t > 0:
            estado = transicao @ estado
            cov_estado = transicao @ cov_estado @ transicao.T + cov_choques
        inovacao = medias[t] - observacao @ estado
        cov_estado_observacao = cov_estado @ observacao.T
        cov_inovacao = observacao @ cov_estado_observacao
        cov_inovacao[0, 0] += variancias_das_medias[t, 0]
        cov_inovacao[1, 1] += variancias_das_medias[t, 1]
        determinante = cov_inovacao[0, 0] * cov_inovacao[1, 1] - cov_inovacao[0, 1] * cov_inovacao[1, 0]
        if not determinante > 0:
            return -math.inf, estado, cov_estado
        inversa = np.array([[cov_inovacao[1, 1], -cov_inovacao[0, 1]],
                            [-cov_inovacao[1, 0], cov_inovacao[0, 0]]]) / determinante
        ganho = cov_estado_observacao @ inversa
        estado = estado + ganho @ inovacao
        fator = identidade - ganho @ observacao
        cov_estado = fator @ cov_estado @ fator.T + (ganho * variancias_das_medias[t]) @ ganho.T
        if t >= periodos_fora_da_verossimilhanca:
            log_verossimilhanca += -0.5 * (2 * math.log(2 * math.pi) + math.log(determinante)
                                           + inovacao @ inversa @ inovacao)
    return log_verossimilhanca, estado, cov_estado


def _pasta_de_compilacao():
    """Pasta onde fica a biblioteca compilada: a da variável de ambiente ou a pasta temporária do sistema."""
    pasta = os.environ.get(VARIAVEL_DA_PASTA_DE_COMPILACAO)
    return Path(pasta) if pasta else Path(tempfile.gettempdir()) / "abssm_compilado"


def _carrega_biblioteca(compilador, opcoes, bibliotecas):
    """Compila kf.c (se ainda não compilado com este comando) e devolve a função kf.

    O arquivo compilado leva no nome o resumo do código-fonte e do comando; assim, mudar o compilador ou as
    opções gera outra biblioteca. A compilação grava em arquivo temporário e renomeia ao final, de modo que
    processos em paralelo não leem um arquivo pela metade.
    """
    chave = (compilador, tuple(opcoes), tuple(bibliotecas))
    if chave in _bibliotecas_carregadas:
        return _bibliotecas_carregadas[chave]
    resumo = hashlib.sha256(FONTE_EM_C.read_bytes() + repr(chave).encode()).hexdigest()[:16]
    pasta = _pasta_de_compilacao()
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"kf_{resumo}.so"
    if not destino.exists():
        provisorio = pasta / f"kf_{resumo}.{os.getpid()}.so"
        comando = [compilador, *opcoes, str(FONTE_EM_C), "-o", str(provisorio), *bibliotecas]
        try:
            subprocess.run(comando, check=True, capture_output=True, text=True)
        except (OSError, subprocess.CalledProcessError) as erro:
            detalhe = getattr(erro, "stderr", "") or str(erro)
            raise ErroDeConfiguracao(
                f"não foi possível compilar o filtro em C com {' '.join(comando)}: {detalhe.strip()}. Instale um "
                "compilador C (no macOS, xcode-select --install) ou use [filtro] nucleo = \"numpy\" em "
                "configs/parte1.toml.") from erro
        os.replace(provisorio, destino)
        _registro.info("filtro em C compilado em %s", destino)
    biblioteca = ctypes.CDLL(str(destino))
    vetor = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    biblioteca.kf.restype = ctypes.c_double
    biblioteca.kf.argtypes = [ctypes.c_int, ctypes.c_int, vetor, vetor, vetor, vetor, vetor, ctypes.c_double,
                              ctypes.c_int, vetor, vetor]
    _bibliotecas_carregadas[chave] = biblioteca.kf
    return biblioteca.kf


class FiltroEmC:
    """Núcleo em C: mesma interface de filtra_duas_series (legado/parte1/sim_cap1.py:113-116)."""

    def __init__(self, compilador, opcoes, bibliotecas):
        self._kf = _carrega_biblioteca(compilador, opcoes, bibliotecas)

    def __call__(self, medias, variancias_das_medias, transicao, cov_choques, observacao, variancia_inicial,
                 periodos_fora_da_verossimilhanca):
        dimensao = len(transicao)
        if dimensao > DIMENSAO_MAXIMA_DO_ESTADO:
            raise ValueError(f"kf.c aceita estado de dimensão até {DIMENSAO_MAXIMA_DO_ESTADO}; recebeu {dimensao}")
        estado = np.empty(dimensao)
        cov_estado = np.empty((dimensao, dimensao))
        log_verossimilhanca = self._kf(len(medias), dimensao, medias, variancias_das_medias, transicao, cov_choques,
                                       observacao, variancia_inicial, periodos_fora_da_verossimilhanca, estado,
                                       cov_estado.reshape(-1))
        return log_verossimilhanca, estado, cov_estado


def cria_filtro(cfg):
    """Núcleo do filtro pedido em configs/parte1.toml [filtro] (cfg: abssm.parte1.parametros.Filtro)."""
    if cfg.nucleo == "numpy":
        return filtra_duas_series
    return FiltroEmC(cfg.compilador, cfg.opcoes_de_compilacao, cfg.bibliotecas)


def compilador_disponivel(cfg):
    """True se o núcleo em C compila nesta máquina (usado pelos testes para decidir o que comparar)."""
    try:
        FiltroEmC(cfg.compilador, cfg.opcoes_de_compilacao, cfg.bibliotecas)
    except ErroDeConfiguracao:
        return False
    return True
