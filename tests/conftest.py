from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import relogio, repositorio
from app.main import app

from auxiliares import R0


@pytest.fixture(autouse=True)
def relogio_congelado(monkeypatch):
    """Todo teste roda com o relógio em R0 (2026-06-15T15:00Z), nunca na data real.

    Os testes que precisam de outro instante usam a fixture `congelar_relogio`.
    """
    monkeypatch.setattr(relogio, "agora_utc", lambda: R0)


@pytest.fixture
def congelar_relogio(monkeypatch):
    """Devolve uma função `congelar("2026-06-15T02:30:00+00:00")` que muda o instante atual."""

    def _congelar(instante_iso: str) -> datetime:
        instante = datetime.fromisoformat(instante_iso)
        assert instante.tzinfo is not None, "informe o fuso, por exemplo +00:00"
        instante = instante.astimezone(timezone.utc)
        monkeypatch.setattr(relogio, "agora_utc", lambda: instante)
        return instante

    return _congelar


@pytest.fixture
def client():
    """Cliente HTTP em processo, com o repositório vazio a cada teste."""
    repositorio.limpar()
    with TestClient(app) as c:
        yield c
    repositorio.limpar()


@pytest.fixture
def client_sem_excecoes():
    """Igual a `client`, mas um erro interno vira resposta 500 em vez de exceção no teste.

    Usado onde a verificação é "nunca responde 5xx".
    """
    repositorio.limpar()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    repositorio.limpar()
