"""Controller: painel do administrador."""
from datetime import date

import streamlit as st

from agenda_lah.controllers._comum import tratar_cancelamento
from agenda_lah.models import agendamento_repo, catalogo_repo
from agenda_lah.views import admin_view, componentes


def painel():
    componentes.titulo("Painel do administrador")
    t_func, t_serv, t_vinc, t_agenda = admin_view.abas()

    with t_func:
        acao = admin_view.profissionais(catalogo_repo.profissionais_ativos())
        if acao:
            if "novo" in acao:
                catalogo_repo.criar_profissional(acao["novo"])
            else:
                catalogo_repo.desativar_profissional(acao["desativar"])
            st.rerun()

    with t_serv:
        acao = admin_view.servicos(catalogo_repo.servicos_ativos())
        if acao:
            if "novo" in acao:
                catalogo_repo.criar_servico(*acao["novo"])
            else:
                catalogo_repo.desativar_servico(acao["desativar"])
            st.rerun()

    with t_vinc:
        funcs = {f["id"]: f["nome"] for f in catalogo_repo.profissionais_ativos()}
        servs = {s["id"]: s["nome"] for s in catalogo_repo.servicos_ativos()}
        if not funcs or not servs:
            componentes.info("Cadastre profissionais e serviços primeiro.")
        else:
            salvar = admin_view.vinculos(funcs, servs,
                                         lambda fid: [s["id"] for s in catalogo_repo.servicos_do_profissional(fid)])
            if salvar:
                catalogo_repo.definir_vinculos(*salvar)
                componentes.sucesso("Salvo.")

    with t_agenda:
        dia = admin_view.escolher_dia()
        linhas = agendamento_repo.do_dia(dia.isoformat())
        pedido = componentes.lista_agendamentos(linhas, "adm", date.today().isoformat())
        tratar_cancelamento(pedido, linhas, restringir=False)
