"""Padrões de resiliência para integrações: retry, idempotência e rate limit.

Demonstra o lado "produto escalável": falhas transitórias com backoff
exponencial, processamento idempotente por chave e limite de taxa. Tudo com
dependências injetáveis (dormir/relógio) para testes determinísticos.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

Dormir = Callable[[float], None]


def executar_com_retry[T](
    fn: Callable[[], T],
    tentativas: int = 3,
    backoff_inicial: float = 0.1,
    dormir: Dormir = time.sleep,
    excecoes: tuple[type[BaseException], ...] = (TimeoutError, ConnectionError),
) -> T:
    """Executa ``fn`` com retry e backoff exponencial em erros transitórios.

    Args:
        fn: Operação a executar.
        tentativas: Número total de tentativas (>= 1).
        backoff_inicial: Espera da 1ª falha; dobra a cada nova falha.
        dormir: Função usada para aguardar (injetável em testes).
        excecoes: Exceções consideradas transitórias.

    Returns:
        Resultado de ``fn``.

    Raises:
        ValueError: Se ``tentativas`` for menor que 1.
        BaseException: A última exceção quando todas as tentativas falham.
    """
    if tentativas < 1:
        raise ValueError("tentativas deve ser >= 1")

    espera = backoff_inicial
    for i in range(tentativas):
        try:
            return fn()
        except excecoes:
            if i == tentativas - 1:
                raise
            dormir(espera)
            espera *= 2
    raise RuntimeError("inalcançável")  # pragma: no cover


class Idempotencia:
    """Registra chaves processadas para evitar efeitos duplicados."""

    def __init__(self) -> None:
        """Cria um registro de idempotência vazio."""
        self._resultados: dict[str, Any] = {}

    def processar[T](self, chave: str, fn: Callable[[], T]) -> T:
        """Executa ``fn`` uma única vez para a chave.

        Args:
            chave: Identificador do evento (ex.: id do webhook).
            fn: Operação a executar na primeira ocorrência.

        Returns:
            Resultado guardado (reaproveitado em chaves repetidas).
        """
        if chave not in self._resultados:
            self._resultados[chave] = fn()
        return self._resultados[chave]

    @property
    def chaves(self) -> set[str]:
        """Conjunto de chaves já processadas."""
        return set(self._resultados)


class RateLimiter:
    """Limite de taxa por janela deslizante simples (token bucket fixo)."""

    def __init__(
        self,
        capacidade: int,
        intervalo: float,
        relogio: Callable[[], float] = time.monotonic,
    ) -> None:
        """Configura o limite.

        Args:
            capacidade: Máximo de chamadas por intervalo.
            intervalo: Duração da janela em segundos.
            relogio: Fonte de tempo injetável (inicia em 0 nos testes).

        Raises:
            ValueError: Se capacidade ou intervalo não forem positivos.
        """
        if capacidade < 1 or intervalo <= 0:
            raise ValueError("capacidade e intervalo devem ser positivos")
        self._capacidade = capacidade
        self._intervalo = intervalo
        self._relogio = relogio
        self._inicio = relogio()
        self._usados = 0

    def permitir(self) -> bool:
        """Tenta consumir uma permita da janela atual.

        Returns:
            ``True`` se dentro do limite; ``False`` se excedeu.
        """
        agora = self._relogio()
        if agora - self._inicio >= self._intervalo:
            self._inicio = agora
            self._usados = 0
        if self._usados >= self._capacidade:
            return False
        self._usados += 1
        return True
