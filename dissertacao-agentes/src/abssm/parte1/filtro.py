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
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from abssm.infra.configuracao import ErroDeConfiguracao
from abssm.infra.es import soma_de_verificacao
from abssm.parte1.parametros import DIMENSAO_MAXIMA_DO_ESTADO, raiz_do_repositorio

_registro = logging.getLogger(__name__)

FONTE_EM_C = Path(__file__).with_name("kf.c")
VARIAVEL_DA_PASTA_DE_COMPILACAO = "ABSSM_PASTA_DE_COMPILACAO"
# Pasta padrão da biblioteca compilada, relativa à raiz do repositório: dentro de resultados/, que fica fora do
# controle de versão (docs/escolhas_de_implementacao.md, E1-03-03).
PASTA_PADRAO_DE_COMPILACAO = ("resultados", ".compilado")
VERSAO_DESCONHECIDA = "não foi possível consultar a versão do compilador"
SEGUNDOS_PARA_CONSULTAR_A_VERSAO = 20             # limite da chamada "<compilador> --version"; não entra em conta
_bibliotecas_carregadas = {}                      # uma biblioteca carregada por processo e por configuração
_versoes_consultadas = {}                         # uma consulta de versão por processo e por compilador


@dataclass(frozen=True)
class NucleoCompilado:
    """Identificação da biblioteca do filtro em C usada por uma execução (vai para o manifesto)."""

    versao_do_compilador: str      # primeira linha de "<compilador> --version"
    comando: str                   # comando de compilação, com os caminhos reduzidos ao nome do arquivo
    arquivo: str                   # nome do arquivo da biblioteca carregada
    sha256: str                    # soma de verificação da biblioteca carregada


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
    """Pasta onde fica a biblioteca compilada: a da variável de ambiente ou resultados/.compilado no repositório."""
    pasta = os.environ.get(VARIAVEL_DA_PASTA_DE_COMPILACAO)
    return Path(pasta) if pasta else raiz_do_repositorio().joinpath(*PASTA_PADRAO_DE_COMPILACAO)


def versao_do_compilador(compilador):
    """Primeira linha de "<compilador> --version"; VERSAO_DESCONHECIDA se a consulta falhar.

    O nome do comando não identifica o compilador (no macOS, "gcc" é o Clang da Apple), e as estimativas por
    máxima verossimilhança mudam com o compilador (legado/parte1/README.md:51).
    """
    if compilador not in _versoes_consultadas:
        try:
            processo = subprocess.run([compilador, "--version"], capture_output=True, text=True,
                                      timeout=SEGUNDOS_PARA_CONSULTAR_A_VERSAO)
            linhas = processo.stdout.strip().splitlines() if processo.returncode == 0 else []
        except (OSError, subprocess.SubprocessError):
            linhas = []
        _versoes_consultadas[compilador] = linhas[0].strip() if linhas else VERSAO_DESCONHECIDA
    return _versoes_consultadas[compilador]


def _arquivo_da_biblioteca(compilador, opcoes, bibliotecas):
    """Caminho da biblioteca compilada para este código-fonte, este comando e esta versão do compilador.

    O nome leva o resumo dos três; assim, mudar a fonte, as opções ou o compilador (inclusive a versão, com o
    mesmo nome de comando) gera outra biblioteca em vez de reaproveitar a antiga.
    """
    chave = (compilador, tuple(opcoes), tuple(bibliotecas), versao_do_compilador(compilador))
    resumo = hashlib.sha256(FONTE_EM_C.read_bytes() + repr(chave).encode()).hexdigest()[:16]
    return _pasta_de_compilacao() / f"kf_{resumo}.so"


def _comando_de_compilacao(compilador, opcoes, bibliotecas, fonte, destino):
    """Comando do código antigo: gcc -O3 -march=native -shared -fPIC kf.c -o kf.so -lm (sim_cap1.py:9-10)."""
    return [compilador, *opcoes, str(fonte), "-o", str(destino), *bibliotecas]


def _carrega_biblioteca(compilador, opcoes, bibliotecas):
    """Compila kf.c (se ainda não compilado com este comando e este compilador) e devolve a função kf.

    A compilação grava em arquivo temporário e renomeia ao final, de modo que processos em paralelo não leem
    um arquivo pela metade.
    """
    chave = (compilador, tuple(opcoes), tuple(bibliotecas))
    if chave in _bibliotecas_carregadas:
        return _bibliotecas_carregadas[chave]
    destino = _arquivo_da_biblioteca(compilador, opcoes, bibliotecas)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not destino.exists():
        provisorio = destino.with_name(f"{destino.stem}.{os.getpid()}.so")
        comando = _comando_de_compilacao(compilador, opcoes, bibliotecas, FONTE_EM_C, provisorio)
        try:
            subprocess.run(comando, check=True, capture_output=True, text=True)
        except (OSError, subprocess.CalledProcessError) as erro:
            detalhe = getattr(erro, "stderr", "") or str(erro)
            raise ErroDeConfiguracao(
                f"não foi possível compilar o filtro em C com {' '.join(comando)}: {detalhe.strip()}. Instale um "
                "compilador C (no macOS, xcode-select --install) ou use [filtro] nucleo = \"numpy\" em "
                "configs/parte1.toml.") from erro
        os.replace(provisorio, destino)
        _registro.info("filtro em C compilado em %s (%s)", destino.name, versao_do_compilador(compilador))
    biblioteca = ctypes.CDLL(str(destino))
    vetor = np.ctypeslib.ndpointer(np.float64, flags="C_CONTIGUOUS")
    biblioteca.kf.restype = ctypes.c_double
    biblioteca.kf.argtypes = [ctypes.c_int, ctypes.c_int, vetor, vetor, vetor, vetor, vetor, ctypes.c_double,
                              ctypes.c_int, vetor, vetor]
    _bibliotecas_carregadas[chave] = biblioteca.kf
    return biblioteca.kf


def identifica_nucleo_compilado(cfg):
    """Compilador, comando e soma de verificação da biblioteca que o núcleo em C usa nesta máquina.

    cfg: abssm.parte1.parametros.Filtro. Compila a biblioteca se ainda não existir (como a primeira chamada do
    filtro faria). Os caminhos do comando são reduzidos ao nome do arquivo, para o manifesto não depender da
    pasta do usuário.
    """
    _carrega_biblioteca(cfg.compilador, cfg.opcoes_de_compilacao, cfg.bibliotecas)
    arquivo = _arquivo_da_biblioteca(cfg.compilador, cfg.opcoes_de_compilacao, cfg.bibliotecas)
    comando = _comando_de_compilacao(cfg.compilador, cfg.opcoes_de_compilacao, cfg.bibliotecas, FONTE_EM_C.name,
                                     arquivo.name)
    return NucleoCompilado(versao_do_compilador=versao_do_compilador(cfg.compilador), comando=" ".join(comando),
                           arquivo=arquivo.name, sha256=soma_de_verificacao(arquivo))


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
