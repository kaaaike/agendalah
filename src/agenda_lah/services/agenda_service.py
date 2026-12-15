"""Service: regras da agenda (lacunas, "o serviço cabe?", conflito, sorteio, cancelamento).
`agora` é injetável para testar horário sem mexer no relógio."""
import random
from datetime import date, datetime, timedelta

from agenda_lah import config
from agenda_lah.models import agendamento_repo, catalogo_repo
from agenda_lah.services.erros import ErroNegocio
from agenda_lah.utils import apenas_digitos


def proximos_dias(n, hoje=None):
    hoje = hoje or date.today()
    dias = (hoje + timedelta(i) for i in range(n))
    return [d.isoformat() for d in dias if d.weekday() in config.DIAS_ABERTOS]


def lacunas(func_id, dia, agora=None):
    """Intervalos livres do profissional no dia. Daqui sai a regra 'o serviço cabe?'."""
    agora = agora or datetime.now()
    d = date.fromisoformat(dia)
    if d.weekday() not in config.DIAS_ABERTOS:
        return []
    cursor = config.ABERTURA
    if d == agora.date():  # não oferece horários que já passaram
        cursor = max(cursor, (agora.hour * 60 + agora.minute) // config.PASSO * config.PASSO + config.PASSO)
    livres = []
    for o in agendamento_repo.ocupados(func_id, dia):
        if o["inicio_min"] > cursor:
            livres.append((cursor, o["inicio_min"]))
        cursor = max(cursor, o["fim_min"])
    if cursor < config.FECHAMENTO:
        livres.append((cursor, config.FECHAMENTO))
    return livres


def horarios_livres(func_id, dia, duracao, agora=None):
    """Inícios possíveis: o serviço inteiro precisa caber dentro de uma lacuna."""
    return [t for ini, fim in lacunas(func_id, dia, agora)
            for t in range(ini, fim - duracao + 1, config.PASSO)]


def consultar(serv, profs, datas, horario, agora=None):
    """Cruza o pedido com a agenda e classifica o caso:
    ok | ocupado (data tem vaga, horário não) | nao_cabe (lacunas menores que o serviço)
    | sem_horario (agenda cheia/dia fechado) | encerrado (hoje já passou do expediente)."""
    agora = agora or datetime.now()
    dur = serv["duracao_min"]

    def livres(dias):
        achados = ((d, p, t) for d in dias for p in profs for t in horarios_livres(p["id"], d, dur, agora))
        return sorted(achados, key=lambda x: (x[0], x[1]["nome"], x[2]))

    na_data = livres(datas)
    exatos = [x for x in na_data if horario is None or x[2] == horario]
    if exatos:
        return "ok", exatos
    if na_data:
        return "ocupado", na_data
    # sem vaga nas datas pedidas: busca alternativas e separa "lacuna pequena" de "agenda cheia"
    alternativas = livres(proximos_dias(14, agora.date()))
    if set(datas) == {agora.date().isoformat()} and agora.hour * 60 + agora.minute >= config.FECHAMENTO:
        return "encerrado", alternativas
    cabe_algo = any(lacunas(p["id"], d, agora) for d in datas for p in profs)
    return ("nao_cabe" if cabe_algo else "sem_horario"), alternativas


def agendar(cliente_id, func_id, serv_id, dia, inicio, agora=None):
    """Devolve o id do agendamento, ou None se o horário já passou ou foi tomado."""
    agora = agora or datetime.now()
    if dia < agora.date().isoformat():
        return None
    if dia == agora.date().isoformat() and inicio <= agora.hour * 60 + agora.minute:
        return None
    dur = catalogo_repo.servico(serv_id)["duracao_min"]
    return agendamento_repo.inserir_sem_conflito(cliente_id, func_id, serv_id, dia, inicio,
                                                 inicio + dur, agora.isoformat())


def agendar_aleatorio(cliente_id, serv_id, dia, inicio, agora=None):
    """Sorteia entre os profissionais do serviço que estão livres nesse horário."""
    dur = catalogo_repo.servico(serv_id)["duracao_min"]
    candidatos = [p for p in catalogo_repo.profissionais_do_servico(serv_id)
                  if inicio in horarios_livres(p["id"], dia, dur, agora)]
    random.shuffle(candidatos)
    for p in candidatos:  # se alguém ocupar o horário no meio do caminho, tenta o próximo
        ag = agendar(cliente_id, p["id"], serv_id, dia, inicio, agora)
        if ag:
            return ag
    return None

def buscar_convidado(protocolo=None, telefone=""):
    """Consulta pública: basta o telefone OU o protocolo. Devolve (linhas, pode_cancelar).
    Só o telefone autoriza cancelar: o protocolo é sequencial e fácil de adivinhar, então sozinho é só leitura.
    Com os dois informados, o protocolo restringe o resultado do telefone."""
    tel = apenas_digitos(telefone)
    if tel:
        linhas = agendamento_repo.por_telefone_convidado(tel)
        if protocolo:
            linhas = [a for a in linhas if a["id"] == protocolo]
        return linhas, True
    if protocolo:
        return agendamento_repo.por_protocolo_convidado(protocolo), False
    raise ErroNegocio("Informe o telefone ou o número do protocolo.")

def cancelar(ag_id, motivo, cliente_id=None, agora=None):
    """Motivo é obrigatório. A vaga reabre sozinha: a agenda só conta status 'confirmado'."""
    motivo = (motivo or "").strip()
    if len(motivo) < config.MOTIVO_MIN:
        raise ErroNegocio(f"Informe o motivo do cancelamento (mínimo {config.MOTIVO_MIN} caracteres).")
    agendamento_repo.cancelar(ag_id, motivo, (agora or datetime.now()).isoformat(), cliente_id)
