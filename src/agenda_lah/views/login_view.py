"""View: tela de entrada. Devolve a ação escolhida; quem decide o que fazer é o controller."""
import streamlit as st

from agenda_lah import config


def render(dica_admin=None):
    _, centro, _ = st.columns([1, 2, 1])
    centro.image(str(config.ASSETS / "logo_vertical.png"), width="stretch")
    entrar, criar, sem_conta = st.tabs(["Entrar", "Criar conta de cliente", "Continuar sem conta"])
    acao = None
    with entrar:
        with st.form("login"):
            email = st.text_input("E-mail")
            senha = st.text_input("Senha", type="password")
            if st.form_submit_button("Entrar"):
                acao = {"tipo": "login", "email": email, "senha": senha}
        if dica_admin:
            st.caption(dica_admin)
    with criar:
        with st.form("cadastro"):
            nome = st.text_input("Nome")
            email = st.text_input("E-mail", key="cad_email")
            senha = st.text_input("Senha (mín. 6 caracteres)", type="password", key="cad_senha")
            tel = st.text_input("Telefone com DDD (opcional)")
            if st.form_submit_button("Criar conta"):
                acao = {"tipo": "cadastro", "nome": nome, "email": email, "senha": senha, "telefone": tel}
    with sem_conta:
        st.write("Agende só com nome e telefone, sem senha. Sem conta não há histórico: "
                 "guarde o número do agendamento para consultar ou cancelar depois.")
        if st.button("Continuar sem conta"):
            acao = {"tipo": "convidado"}
    return acao


def feedback(tipo, msg):
    {"erro": st.error, "aviso": st.warning, "sucesso": st.success}[tipo](msg)
