"""Testes offline dos padrões de resiliência."""

from __future__ import annotations

import pytest

from resiliencia import Idempotencia, RateLimiter, executar_com_retry


def test_retry_sucede_na_terceira() -> None:
    """Falhas transitórias são superadas dentro do limite de tentativas."""
    chamadas = {"n": 0}
    esperas: list[float] = []

    def fn() -> str:
        chamadas["n"] += 1
        if chamadas["n"] < 3:
            raise TimeoutError("timeout")
        return "ok"

    assert executar_com_retry(fn, tentativas=3, dormir=esperas.append) == "ok"
    assert chamadas["n"] == 3
    assert esperas == [0.1, 0.2]


def test_retry_esgota_e_propaga() -> None:
    """Quando todas as tentativas falham, a última exceção sobe."""

    def fn() -> str:
        raise ConnectionError("sem rede")

    with pytest.raises(ConnectionError):
        executar_com_retry(fn, tentativas=2, dormir=lambda _: None)


def test_retry_nao_repite_excecao_nao_transitoria() -> None:
    """Exceção fora da lista propaga na primeira ocorrência."""
    chamadas = {"n": 0}

    def fn() -> str:
        chamadas["n"] += 1
        raise ValueError("bug")

    with pytest.raises(ValueError):
        executar_com_retry(fn, tentativas=3, dormir=lambda _: None)
    assert chamadas["n"] == 1


def test_retry_tentativas_invalidas() -> None:
    """tentativas < 1 levanta ValueError."""
    with pytest.raises(ValueError, match="tentativas"):
        executar_com_retry(lambda: "x", tentativas=0)


def test_idempotencia_executa_uma_vez() -> None:
    """Mesma chave executa a operação apenas uma vez."""
    idem = Idempotencia()
    contador = {"n": 0}

    def fn() -> int:
        contador["n"] += 1
        return contador["n"]

    assert idem.processar("evt-1", fn) == 1
    assert idem.processar("evt-1", fn) == 1
    assert contador["n"] == 1
    assert idem.chaves == {"evt-1"}


def test_idempotencia_chaves_distintas() -> None:
    """Chaves diferentes executam cada uma."""
    idem = Idempotencia()
    assert idem.processar("a", lambda: 1) == 1
    assert idem.processar("b", lambda: 2) == 2


def test_rate_limiter_bloqueia_depois_da_capacidade() -> None:
    """Limite permite N chamadas e bloqueia a N+1 na mesma janela."""
    agora = {"t": 0.0}
    limiter = RateLimiter(capacidade=2, intervalo=60, relogio=lambda: agora["t"])
    assert [limiter.permitir() for _ in range(3)] == [True, True, False]


def test_rate_limiter_renova_janela() -> None:
    """Após o intervalo, o limite é reaberto."""
    agora = {"t": 0.0}
    limiter = RateLimiter(capacidade=1, intervalo=10, relogio=lambda: agora["t"])
    assert limiter.permitir() is True
    assert limiter.permitir() is False
    agora["t"] = 10.0
    assert limiter.permitir() is True


def test_rate_limiter_parametros_invalidos() -> None:
    """Capacidade/intervalo não positivos levantam ValueError."""
    with pytest.raises(ValueError):
        RateLimiter(capacidade=0, intervalo=1)
    with pytest.raises(ValueError):
        RateLimiter(capacidade=1, intervalo=0)
