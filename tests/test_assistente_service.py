"""O Groq é simulado: testamos as nossas regras, não o modelo."""
import json

import pytest

from agenda_lah.services import assistente_service as ass, groq_client
from conftest import AGORA


@pytest.fixture
def groq(monkeypatch):
    def configurar(resposta):
        def falso(sistema, usuario, json_mode=False):
            if json_mode:
                return json.dumps(resposta)
            raise RuntimeError("sem redação")  # força o texto determinístico
        monkeypatch.setattr(groq_client, "perguntar", falso)
    return configurar


def test_profissional_sem_servico_lista_so_os_dele(salao, groq):
    groq({"profissional": "Bia"})
    texto, botoes = ass.responder("quero marcar com a Bia", {}, AGORA)
    assert texto.startswith("Com Bia temos: Corte de cabelo") and "Micro" not in texto and botoes == []


def test_servico_que_o_profissional_nao_faz(salao, groq):
    groq({"profissional": "Bia", "servico": "Micro 2h"})
    assert "não realiza" in ass.responder("micro com a Bia", {}, AGORA)[0]


def test_sorteio_so_com_pedido_explicito(salao, groq):
    groq({"servico": "Corte de cabelo", "aleatorio": True})
    _, botoes = ass.responder("corte de cabelo, tanto faz o profissional", {}, AGORA)
    assert botoes and all(b[1] == 0 for b in botoes)  # id 0 = profissional aleatório
    groq({"servico": "Corte de cabelo", "aleatorio": False})
    _, botoes = ass.responder("corte de cabelo", {}, AGORA)
    assert botoes and all(b[1] != 0 for b in botoes)


def test_ok_gera_botoes_com_ids_reais(salao, groq):
    groq({"servico": "Corte de cabelo", "profissional": "Ana", "datas": ["2026-12-15"], "horario": "10:00"})
    texto, botoes = ass.responder("corte com a Ana terça às 10h", {}, AGORA)
    assert botoes[0][0] == "2026-12-15" and botoes[0][1] == salao["ana"] and botoes[0][4] == 600


def test_falha_do_groq_nao_derruba_o_app(salao, monkeypatch):
    def quebra(*a, **k):
        raise RuntimeError("GROQ_API_KEY não definida")
    monkeypatch.setattr(groq_client, "perguntar", quebra)
    assert "indisponível" in ass.responder("quero um corte", {}, AGORA)[0]


def test_pedir_telefone_nao_chama_o_groq(salao, monkeypatch):
    monkeypatch.setattr(groq_client, "perguntar", lambda *a, **k: pytest.fail("não devia chamar"))
    assert "telefone" in ass.responder("qual o telefone para ligar?", {}, AGORA)[0].lower()
