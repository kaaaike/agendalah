"""Controller: fluxo do cliente (formulário, assistente, histórico/consulta). Dono do session_state."""
from datetime import date, timedelta

import streamlit as st

from agenda_lah import config
from agenda_lah.controllers._comum import tratar_cancelamento
from agenda_lah.models import agendamento_repo, catalogo_repo
from agenda_lah.services import agenda_service, assistente_service, auth_service, mensagens
from agenda_lah.services.erros import ErroNegocio
from agenda_lah.utils import apenas_digitos
from agenda_lah.views import cliente_view, componentes

SAUDACAO = ("Olá! Diga o serviço, os dias e o horário que prefere e eu confiro a agenda. "
            "Ex.: *quero sobrancelha sexta ou sábado às 10h*.")


def _cliente_id(user):
    """Conta: usa o id logado. Convidado: cria um registro leve com nome/telefone da lateral."""
    if user["perfil"] != "convidado":
        return user["id"]
    try:
        return auth_service.criar_convidado(st.session_state.get("g_nome", ""), st.session_state.get("g_tel", ""))
    except ErroNegocio as e:
        componentes.aviso(str(e))
        return None


def _agendar(cid, fid, sid, dia, hora):
    if fid == config.ALEATORIO:
        return agenda_service.agendar_aleatorio(cid, sid, dia, hora)
    return agenda_service.agendar(cid, fid, sid, dia, hora)


def pagina_agendar(user):
    funcs = {f["id"]: f["nome"] for f in catalogo_repo.profissionais_ativos()}
    if not funcs:
        componentes.info("Ainda não há profissionais cadastrados.")
        return
    # ordem: profissional (ou sorteio) → serviço → data → horário
    fid = cliente_view.escolher_profissional(funcs)
    aleatorio = fid == config.ALEATORIO
    servicos = catalogo_repo.servicos_com_profissional() if aleatorio else catalogo_repo.servicos_do_profissional(fid)
    servs = {s["id"]: s for s in servicos}
    if not servs:
        componentes.aviso(f"Não há serviços disponíveis para essa escolha. Ligue para {config.TELEFONE}.")
        return
    sid = cliente_view.escolher_servico(servs, fid)
    serv = servs[sid]
    profs = catalogo_repo.profissionais_do_servico(sid) if aleatorio else catalogo_repo.profissional(fid)
    hoje = date.today()
    dia = cliente_view.escolher_data(hoje, hoje + timedelta(config.DIAS_A_FRENTE))
    # no modo aleatório, a lista é a união dos horários de quem realiza o serviço
    livres = sorted({t for p in profs for t in agenda_service.horarios_livres(p["id"], dia, serv["duracao_min"])})
    if not livres:  # mostra o motivo (agenda cheia, lacuna pequena...) e as alternativas
        status, opcoes = agenda_service.consultar(serv, profs, [dia], None)
        componentes.info(mensagens.montar_mensagem(status, serv, opcoes, anonimo=aleatorio))
        return
    hora = cliente_view.escolher_horario(livres)
    if cliente_view.confirmar():
        cid = _cliente_id(user)
        if cid:
            ag = _agendar(cid, fid, sid, dia, hora)
            if ag:
                componentes.sucesso(mensagens.texto_detalhes(agendamento_repo.detalhes(ag)))
            else:
                componentes.erro("Esse horário acabou de ser ocupado. Escolha outro.")


def pagina_assistente(user):
    ss = st.session_state
    ss.setdefault("chat", [{"role": "assistant", "content": SAUDACAO}])
    ss.setdefault("pedido", {})  # o que o cliente já disse (serviço, datas...) entre mensagens
    ss.setdefault("opcoes_chat", [])
    acao = cliente_view.chat(ss.chat, ss.opcoes_chat)
    if acao and acao["tipo"] == "botao":
        d, fid, _nome, sid, t = ss.opcoes_chat[acao["indice"]]
        cid = _cliente_id(user)
        if cid:
            ag = _agendar(cid, fid, sid, d, t)
            msg = ("✅ " + mensagens.texto_detalhes(agendamento_repo.detalhes(ag))) if ag else \
                "Esse horário acabou de ser ocupado. Me diga outro dia ou horário que eu confiro de novo."
            ss.chat.append({"role": "assistant", "content": msg})
            ss.opcoes_chat, ss.pedido = [], {}
            st.rerun()
    elif acao:
        ss.chat.append({"role": "user", "content": acao["texto"]})
        with st.spinner("Consultando a agenda..."):
            resposta, botoes = assistente_service.responder(acao["texto"], ss.pedido)
        ss.chat.append({"role": "assistant", "content": resposta})
        ss.opcoes_chat = botoes
        st.rerun()
    if cliente_view.nova_conversa():
        for k in ("chat", "pedido", "opcoes_chat"):
            ss.pop(k, None)
        st.rerun()


def pagina_meus(user):
    linhas = agendamento_repo.do_cliente(user["id"])
    hoje = date.today().isoformat()
    proximos = [a for a in linhas if a["status"] == "confirmado" and a["data"] >= hoje]
    ids = {a["id"] for a in proximos}
    pedido = cliente_view.meus_agendamentos(proximos[::-1], [a for a in linhas if a["id"] not in ids], hoje)
    tratar_cancelamento(pedido, linhas, restringir=True)


def pagina_consulta(_user):
    """Convidado: consulta por telefone (mostra todos daquele número) ou por protocolo (um agendamento)."""
    busca = cliente_view.form_consulta()
    if busca:
        st.session_state.busca = busca  # guardado para o cancelamento sobreviver ao rerun
    if not st.session_state.get("busca"):
        return
    protocolo, tel = st.session_state.busca
    try:
        linhas, pode_cancelar = agenda_service.buscar_convidado(protocolo, tel)
    except ErroNegocio as e:
        componentes.aviso(str(e))
        return
    if not linhas:
        componentes.erro("Não encontramos agendamentos com esses dados.")
        return
    if not pode_cancelar:
        componentes.info("Para cancelar, busque pelo telefone usado no agendamento.")
    hoje = date.today().isoformat()
    proximos = [a for a in linhas if a["status"] == "confirmado" and a["data"] >= hoje]
    ids = {a["id"] for a in proximos}
    pedido = cliente_view.meus_agendamentos(proximos, [a for a in linhas if a["id"] not in ids], hoje,
                                            privado=True, pode_cancelar=pode_cancelar)
    tratar_cancelamento(pedido, linhas, restringir=True)

def painel(user):
    convidado = user["perfil"] == "convidado"
    paginas = {"Agendar": pagina_agendar, "Assistente": pagina_assistente}
    paginas["Consultar/cancelar" if convidado else "Meus agendamentos"] = pagina_consulta if convidado else pagina_meus
    escolhida = cliente_view.menu(list(paginas))
    componentes.titulo(escolhida)
    paginas[escolhida](user)
