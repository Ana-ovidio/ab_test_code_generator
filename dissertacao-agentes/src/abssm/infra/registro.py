"""Registro de execução: log em texto e manifesto de cada etapa.

Cada etapa grava <pasta de resultados>/<parte>/<etapa>/manifesto.json e execucao.log
(kb/50_requisitos_repositorio.md, "Registro de execução").
"""
import datetime
import json
import logging
import os
import platform
import subprocess
import sys
import time
from importlib import metadata
from pathlib import Path

from abssm.infra.es import grava_json, le_json, soma_de_verificacao

PACOTES_REGISTRADOS = ("numpy", "scipy", "matplotlib", "pytest")
# fontTools detalha em INFO cada fonte embutida nos PDF (centenas de linhas por figura); matplotlib idem
BIBLIOTECAS_RUIDOSAS = ("fontTools", "matplotlib")
FORMATO_DO_LOG = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def _saida_do_comando(argumentos, pasta=None):
    try:
        processo = subprocess.run(argumentos, capture_output=True, text=True, timeout=5, cwd=pasta)
    except (OSError, subprocess.SubprocessError):
        return ""
    return processo.stdout.strip() if processo.returncode == 0 else ""


def _processador():
    sistema = platform.system()
    if sistema == "Linux":
        try:
            with open("/proc/cpuinfo", encoding="utf-8") as arquivo:
                for linha in arquivo:
                    if linha.lower().startswith("model name"):
                        return linha.split(":", 1)[1].strip()
        except OSError:
            pass
    if sistema == "Darwin":
        return _saida_do_comando(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.processor()
    return platform.processor() or platform.machine()


def _memoria_gb():
    sistema = platform.system()
    try:
        if sistema == "Linux":
            with open("/proc/meminfo", encoding="utf-8") as arquivo:
                for linha in arquivo:
                    if linha.startswith("MemTotal"):
                        return round(int(linha.split()[1]) / 1024 ** 2, 1)
        if sistema == "Darwin":
            return round(int(_saida_do_comando(["sysctl", "-n", "hw.memsize"])) / 1024 ** 3, 1)
    except (OSError, ValueError):
        pass
    return None


def descreve_maquina():
    """Máquina e pacotes, com os mesmos campos de ferramentas/ambiente.py (sem nome de usuário nem da máquina)."""
    versoes = {}
    for pacote in PACOTES_REGISTRADOS:
        try:
            versoes[pacote] = metadata.version(pacote)
        except metadata.PackageNotFoundError:
            continue
    return dict(sistema=f"{platform.system()} {platform.release()}", arquitetura=platform.machine(),
                processador=_processador(), nucleos=os.cpu_count(), memoria_gb=_memoria_gb(),
                python=platform.python_version(), pacotes=versoes)


def versao_do_codigo(pasta=None):
    """Identificação da versão do código: git rev-parse HEAD e se havia alterações não registradas."""
    pasta = pasta or Path(__file__).resolve().parent
    identificador = _saida_do_comando(["git", "rev-parse", "HEAD"], pasta)
    estado = _saida_do_comando(["git", "status", "--porcelain"], pasta)
    return dict(commit=identificador or None, alteracoes_nao_registradas=bool(estado) if identificador else None)


def _caminho_relativo(caminho):
    """Caminho relativo à pasta de trabalho, quando possível (o manifesto não grava o nome do usuário)."""
    try:
        return Path(caminho).resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return Path(caminho).name


def _agora():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


class Execucao:
    """Contexto de uma etapa: abre o log, mede o tempo e grava o manifesto ao sair.

    Uso:
        with Execucao(pasta, parte="parte3", etapa="simulacao", perfil="rapido", argumentos=..., configuracao=...) as ex:
            ex.registra_sementes(...); ex.registra_replicas(...); ex.registra_arquivo(caminho)
    O manifesto é gravado também quando a etapa termina com erro (campo "situacao").

    Tempo: "inicio", "fim" e "duracao_segundos" descrevem esta chamada. Quando a etapa continua uma execução
    interrompida (registra_retomada), o manifesto traz também "inicio_da_primeira_execucao", "retomadas" e
    "duracao_acumulada_segundos" (tempo das chamadas anteriores mais o desta); sem retomada, esses campos
    repetem o início e a duração desta chamada, com retomadas = 0. A tabela de docs/execucao.md usa os
    campos acumulados.
    """

    def __init__(self, pasta_resultados, parte, etapa, perfil, argumentos, configuracao, linha_de_comando=None,
                 arquivo_de_configuracao=None):
        # linha_de_comando: argumentos recebidos pela CLI; se omitida, os do processo (sys.argv)
        # configuracao: cópia do conteúdo do arquivo de configuração que a etapa de fato leu
        # arquivo_de_configuracao: caminho desse arquivo
        self.linha_de_comando = list(sys.argv[1:] if linha_de_comando is None else linha_de_comando)
        self.pasta = Path(pasta_resultados) / parte / etapa
        self.parte, self.etapa, self.perfil = parte, etapa, perfil
        self.argumentos, self.configuracao = argumentos, configuracao
        self.arquivo_de_configuracao = arquivo_de_configuracao
        self.sementes, self.replicas, self.arquivos, self.observacoes = {}, {}, [], []
        self.inicio_da_primeira_execucao, self.segundos_anteriores, self.retomadas = None, 0.0, 0
        self.manifesto_anterior = None
        self._manipulador = None

    def __enter__(self):
        self.pasta.mkdir(parents=True, exist_ok=True)
        caminho_do_manifesto = self.pasta / "manifesto.json"
        if caminho_do_manifesto.exists():      # manifesto da chamada anterior desta etapa, antes de ser regravado
            try:
                self.manifesto_anterior = le_json(caminho_do_manifesto)
            except json.JSONDecodeError as erro:
                logging.getLogger(__name__).warning("manifesto anterior ilegível em %s (%s); será regravado",
                                                    caminho_do_manifesto, erro)
        self._inicio_relogio = time.time()
        self.inicio = _agora()
        self.inicio_da_primeira_execucao = self.inicio
        self._manipulador = logging.FileHandler(self.pasta / "execucao.log", mode="w", encoding="utf-8")
        self._manipulador.setFormatter(logging.Formatter(FORMATO_DO_LOG))
        raiz = logging.getLogger()
        raiz.addHandler(self._manipulador)
        if raiz.level == logging.NOTSET or raiz.level > logging.INFO:
            raiz.setLevel(logging.INFO)
        for ruidoso in BIBLIOTECAS_RUIDOSAS:       # mensagens de INFO de terceiros não entram no log da etapa
            logging.getLogger(ruidoso).setLevel(logging.WARNING)
        logging.getLogger(__name__).info("início da etapa %s/%s, perfil %s", self.parte, self.etapa, self.perfil)
        return self

    def registra_sementes(self, **sementes):
        self.sementes.update(sementes)

    def registra_replicas(self, **replicas):
        self.replicas.update(replicas)

    def registra_arquivo(self, caminho):
        self.arquivos.append(Path(caminho))

    def registra_retomada(self, inicio_da_primeira_execucao, segundos_anteriores, retomadas_anteriores):
        """Informa que esta chamada continua uma execução anterior, para que o tempo do manifesto seja o total.

        inicio_da_primeira_execucao: instante (texto ISO) em que a primeira chamada começou; None se
            desconhecido (fica registrado como observação e vale o início desta chamada).
        segundos_anteriores: tempo já gasto nas chamadas anteriores.
        retomadas_anteriores: quantas vezes a execução já havia sido retomada antes desta.
        """
        if inicio_da_primeira_execucao is None:
            self.registra_observacao("retomada sem o início da primeira execução registrado: o campo "
                                     "inicio_da_primeira_execucao repete o início desta chamada")
        else:
            self.inicio_da_primeira_execucao = inicio_da_primeira_execucao
        self.segundos_anteriores = float(segundos_anteriores)
        self.retomadas = int(retomadas_anteriores) + 1

    def segundos_desta_chamada(self):
        return time.time() - self._inicio_relogio

    def tempo_acumulado(self):
        """Bloco de tempo para o arquivo parcial de uma etapa retomável (lido de volta por registra_retomada)."""
        return dict(inicio_da_primeira_execucao=self.inicio_da_primeira_execucao,
                    segundos_acumulados=round(self.segundos_anteriores + self.segundos_desta_chamada(), 3),
                    retomadas=self.retomadas)

    def registra_observacao(self, texto):
        """Observação que vai para o manifesto e para o log (por exemplo, resultado parcial reaproveitado)."""
        self.observacoes.append(texto)
        logging.getLogger(__name__).info(texto)

    def __exit__(self, tipo, valor, rastro):
        fim = _agora()
        duracao = self.segundos_desta_chamada()
        registro = logging.getLogger(__name__)
        if tipo is None:
            registro.info("fim da etapa %s/%s em %.1f s", self.parte, self.etapa, duracao)
        else:
            registro.error("etapa %s/%s interrompida: %s: %s", self.parte, self.etapa, tipo.__name__, valor)
        manifesto = dict(
            parte=self.parte, etapa=self.etapa, perfil=self.perfil,
            situacao="concluida" if tipo is None else f"erro: {tipo.__name__}: {valor}",
            comando=" ".join(["python -m abssm"] + self.linha_de_comando), argumentos=self.argumentos,
            arquivo_de_configuracao=(None if self.arquivo_de_configuracao is None
                                     else _caminho_relativo(self.arquivo_de_configuracao)),
            configuracao=self.configuracao,
            sementes=self.sementes, replicas=self.replicas, inicio=self.inicio, fim=fim,
            duracao_segundos=round(duracao, 3), inicio_da_primeira_execucao=self.inicio_da_primeira_execucao,
            retomadas=self.retomadas, duracao_acumulada_segundos=round(self.segundos_anteriores + duracao, 3),
            maquina=descreve_maquina(), versao_do_codigo=versao_do_codigo(),
            observacoes=self.observacoes,
            arquivos=[dict(arquivo=_caminho_relativo(c), sha256=soma_de_verificacao(c)) for c in self.arquivos if c.exists()])
        grava_json(self.pasta / "manifesto.json", manifesto)
        logging.getLogger().removeHandler(self._manipulador)
        self._manipulador.close()
        return False


def configura_console(nivel=logging.INFO):
    """Envia o log também ao terminal (chamado uma vez pela CLI)."""
    raiz = logging.getLogger()
    if not any(isinstance(m, logging.StreamHandler) and not isinstance(m, logging.FileHandler) for m in raiz.handlers):
        console = logging.StreamHandler()
        console.setFormatter(logging.Formatter(FORMATO_DO_LOG))
        raiz.addHandler(console)
    raiz.setLevel(nivel)
