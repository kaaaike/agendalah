import pytest

from agenda_lah.models import agendamento_repo, catalogo_repo
from agenda_lah.services import agenda_service as ag
from agenda_lah.services.erros import ErroNegocio
from conftest import AGORA, DIA


def _ana(salao):
    return [catalogo_repo.profissional(salao["ana"])[0]]


def _lacuna_de_30(salao):
    """Ana ocupada das 09:30 às 18:00: sobra só a lacuna 09:00–09:30."""
    ag.agendar(1, salao["ana"], salao["bloqueio"]["id"], DIA, 570, AGORA)


def test_servico_longo_nao_cabe_na_lacuna_mas_o_curto_cabe(salao):
    _lacuna_de_30(salao)
    assert ag.consultar(salao["micro"], _ana(salao), [DIA], None, AGORA)[0] == "nao_cabe"
    status, opcoes = ag.consultar(salao["corte"], _ana(salao), [DIA], None, AGORA)
    assert status == "ok" and [t for _, _, t in opcoes] == [540]


def test_horario_pedido_ocupado_mas_ha_outro_na_data(salao):
    _lacuna_de_30(salao)
    assert ag.consultar(salao["corte"], _ana(salao), [DIA], 600, AGORA)[0] == "ocupado"


def test_agenda_cheia_vira_sem_horario(salao):
    _lacuna_de_30(salao)
    ag.agendar(1, salao["ana"], salao["corte"]["id"], DIA, 540, AGORA)
    assert ag.consultar(salao["corte"], _ana(salao), [DIA], None, AGORA)[0] == "sem_horario"


def test_domingo_fechado(salao):
    assert ag.consultar(salao["corte"], _ana(salao), ["2026-12-20"], None, AGORA)[0] == "sem_horario"


def test_hoje_depois_do_expediente_encerrado_com_alternativas(salao):
    tarde = AGORA.replace(hour=19, minute=30)
    status, opcoes = ag.consultar(salao["corte"], _ana(salao), ["2026-12-14"], None, tarde)
    assert status == "encerrado" and opcoes


def test_hoje_nao_oferece_horario_que_ja_passou(salao):
    livres = ag.horarios_livres(salao["ana"], "2026-12-14", 30, AGORA)
    assert min(livres) == 10 * 60 + 30


def test_conflito_e_horario_passado_devolvem_none(salao):
    assert ag.agendar(1, salao["ana"], salao["corte"]["id"], DIA, 600, AGORA)
    assert ag.agendar(1, salao["ana"], salao["corte"]["id"], DIA, 600, AGORA) is None
    assert ag.agendar(1, salao["ana"], salao["corte"]["id"], "2026-12-14", 9 * 60, AGORA) is None
    assert ag.agendar(1, salao["ana"], salao["corte"]["id"], "2026-12-10", 9 * 60, AGORA) is None


def test_cancelar_exige_motivo_e_reabre_a_vaga(salao):
    n = ag.agendar(1, salao["ana"], salao["corte"]["id"], DIA, 600, AGORA)
    with pytest.raises(ErroNegocio):
        ag.cancelar(n, "  ")
    ag.cancelar(n, "Imprevisto no trabalho", agora=AGORA)
    assert 600 in ag.horarios_livres(salao["ana"], DIA, 30, AGORA)
    assert agendamento_repo.detalhes(n)["motivo_cancelamento"] == "Imprevisto no trabalho"


def test_cliente_nao_cancela_agendamento_de_outro(salao):
    n = ag.agendar(1, salao["ana"], salao["corte"]["id"], DIA, 600, AGORA)
    ag.cancelar(n, "tentativa indevida", cliente_id=999, agora=AGORA)
    assert agendamento_repo.detalhes(n)["status"] == "confirmado"


def test_sorteio_escolhe_quem_esta_livre(salao):
    ag.agendar(1, salao["ana"], salao["corte"]["id"], DIA, 600, AGORA)  # Ana ocupada às 10:00
    n = ag.agendar_aleatorio(1, salao["corte"]["id"], DIA, 600, AGORA)
    assert agendamento_repo.detalhes(n)["profissional"] == "Bia"
