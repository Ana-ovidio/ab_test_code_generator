"""Aplicação de uma função a uma lista de itens, em série ou em processos paralelos.

O resultado não depende do número de processos: cada item traz a sua semente e a ordem dos resultados é a
dos itens (multiprocessing.Pool.map).
"""
from multiprocessing import Pool


class Mapeador:
    """mapeador(funcao, itens, tarefas_por_lote) devolve [funcao(item) for item in itens], na ordem.

    Com n_processos > 1 usa um conjunto de processos, aberto uma vez e reaproveitado (uso como contexto).
    """

    def __init__(self, n_processos):
        self.n_processos = max(1, int(n_processos))
        self._processos = None

    def __enter__(self):
        if self.n_processos > 1:
            self._processos = Pool(self.n_processos)
        return self

    def __exit__(self, tipo, valor, rastro):
        if self._processos is not None:
            if tipo is None:
                self._processos.close()
            else:
                self._processos.terminate()
            self._processos.join()
            self._processos = None
        return False

    def __call__(self, funcao, itens, tarefas_por_lote):
        if self._processos is None:
            return [funcao(item) for item in itens]
        return self._processos.map(funcao, itens, chunksize=tarefas_por_lote)
