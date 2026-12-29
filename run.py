"""Demo offline dos padrões de resiliência.

Uso::

    python run.py
"""

from __future__ import annotations

from resiliencia import Idempotencia, RateLimiter, executar_com_retry


def main() -> int:
    """Executa a demo e imprime os resultados.

    Returns:
        ``0`` em sucesso.
    """
    tentativas = {"n": 0}
    esperas: list[float] = []

    def flaky() -> str:
        tentativas["n"] += 1
        if tentativas["n"] < 3:
            raise TimeoutError("rede lenta")
        return "ok"

    print(
        "retry:",
        executar_com_retry(
            flaky, tentativas=3, backoff_inicial=0.1, dormir=esperas.append
        ),
        "| tentativas:",
        tentativas["n"],
        "| esperas:",
        esperas,
    )

    idem = Idempotencia()
    contador = {"n": 0}

    def cobrar() -> int:
        contador["n"] += 1
        return 4990

    print("idem 1:", idem.processar("evt-1", cobrar), "| idem 2:", idem.processar("evt-1", cobrar))
    print("execucoes reais:", contador["n"], "| chaves:", sorted(idem.chaves))

    agora = {"t": 0.0}
    limiter = RateLimiter(capacidade=2, intervalo=60, relogio=lambda: agora["t"])
    print("rate limit:", [limiter.permitir() for _ in range(3)])
    agora["t"] = 61.0
    print("apos janela:", limiter.permitir())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
