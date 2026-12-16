"""Fixtures: banco SQLite temporário por teste e um salão pronto (Ana: corte+micro 2h, Bia: corte)."""
from datetime import datetime

import pytest

from agenda_lah import config
from agenda_lah.models import catalogo_repo
from agenda_lah.services import setup_service

AGORA = datetime(2026, 12, 14, 10, 10)   # segunda-feira, 10h10
DIA = "2026-12-15"                        # terça seguinte


@pytest.fixture
def salao(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "teste.db"))
    setup_service.preparar()
    ana, bia = catalogo_repo.criar_profissional("Ana"), catalogo_repo.criar_profissional("Bia")
    corte = next(s["id"] for s in catalogo_repo.servicos_ativos() if s["nome"] == "Corte de cabelo")
    micro = catalogo_repo.criar_servico("Micro 2h", 120)
    bloqueio = catalogo_repo.criar_servico("Bloqueio", 510)  # 08h30 seguidas: deixa só 09:00–09:30 livre
    catalogo_repo.definir_vinculos(ana, [corte, micro, bloqueio])
    catalogo_repo.definir_vinculos(bia, [corte])
    return {"ana": ana, "bia": bia, "corte": catalogo_repo.servico(corte),
            "micro": catalogo_repo.servico(micro), "bloqueio": catalogo_repo.servico(bloqueio)}
