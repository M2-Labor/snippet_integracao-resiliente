# integracao-resiliente

![Banner](assets/banner.svg)

[![CI](https://github.com/M2-Labor/snippet_integracao-resiliente/actions/workflows/ci.yml/badge.svg)](https://github.com/M2-Labor/snippet_integracao-resiliente/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Tests](https://img.shields.io/badge/tests-9%20passed-brightgreen)

Padrões de resiliência para integrações: **retry com backoff exponencial**,
**idempotência por chave** e **rate limit por janela**. Stdlib only — zero
dependências externas.

## Como rodar

```bash
python run.py
```

Testes:

```bash
python -m pytest -q --cov=resiliencia --cov-report=term
```

## O que prova

- Retry com backoff exponencial (`0.1`, `0.2`, …) e limite de tentativas
- Exceção **não transitória** propaga na hora (não mascara bug)
- Idempotência: mesma chave executa o efeito uma vez; chaves distintas executam cada uma
- Rate limit com renovação de janela via relógio injetado
- 9 testes offline, tempo determinístico (sem `sleep` real)

## Output real

```text
$ python run.py
retry: ok | tentativas: 3 | esperas: [0.1, 0.2]
idem 1: 4990 | idem 2: 4990
execucoes reais: 1 | chaves: ['evt-1']
rate limit: [True, True, False]
apos janela: True
```

## Limitação

Idempotência em memória (não sobrevive a restart) e rate limit por processo.
Próximo passo: persistir chaves em SQLite/Redis e adicionar circuit breaker.

## Estrutura

```text
resiliencia.py     # retry, idempotência e rate limiter
run.py             # demo offline
test_resiliencia.py
```
