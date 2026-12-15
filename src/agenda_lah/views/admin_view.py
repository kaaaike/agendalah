"""View: painel do administrador. Devolve ações; não grava nada."""
from datetime import date

import streamlit as st


def abas():
    return st.tabs(["Profissionais", "Serviços", "Quem faz o quê", "Agenda"])


def profissionais(profs):
    acao = None
    with st.form("novo_func", clear_on_submit=True):
        nome = st.text_input("Nome do profissional")
        if st.form_submit_button("Cadastrar") and nome.strip():
            acao = {"novo": nome.strip()}
    for f in profs:
        c1, c2 = st.columns([4, 1])
        c1.write(f["nome"])
        if c2.button("Desativar", key=f"df{f['id']}"):
            acao = {"desativar": f["id"]}
    return acao


def servicos(servs):
    acao = None
    with st.form("novo_serv", clear_on_submit=True):
        nome = st.text_input("Nome do serviço")
        dur = st.number_input("Duração (minutos)", min_value=30, max_value=480, step=30, value=30)
        if st.form_submit_button("Cadastrar") and nome.strip():
            acao = {"novo": (nome.strip(), int(dur))}
    for s in servs:
        c1, c2 = st.columns([4, 1])
        c1.write(f"{s['nome']} — {s['duracao_min']} min")
        if c2.button("Desativar", key=f"ds{s['id']}"):
            acao = {"desativar": s["id"]}
    return acao


def vinculos(funcs, servs, atuais_de):
    """funcs/servs: {id: nome}. Devolve (profissional_id, [servico_ids]) ao salvar."""
    fid = st.selectbox("Profissional", list(funcs), format_func=funcs.get)
    sel = st.multiselect("Serviços que realiza", list(servs), default=atuais_de(fid),
                         format_func=servs.get, key=f"vinc{fid}")  # key por profissional: não mistura seleções
    return (fid, sel) if st.button("Salvar") else None


def escolher_dia():
    return st.date_input("Dia", value=date.today(), key="ag_dia")
