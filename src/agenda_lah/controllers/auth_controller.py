"""Controller: login, cadastro e entrada como convidado."""
import streamlit as st

from agenda_lah import config
from agenda_lah.services import auth_service
from agenda_lah.services.erros import ErroNegocio
from agenda_lah.views import login_view


def tela_login():
    # a dica com a senha padrão só aparece em desenvolvimento (DEBUG) e com a senha ainda não definida
    dica = (f"Teste local — admin: {config.ADMIN_EMAIL} / {config.ADMIN_SENHA}"
            if config.DEBUG and config.ADMIN_SENHA_PADRAO else None)
    acao = login_view.render(dica)
    if not acao:
        return
    try:
        if acao["tipo"] == "login":
            user = auth_service.login(acao["email"], acao["senha"])
            if user:
                st.session_state.user = user
                st.rerun()
            login_view.feedback("erro", "E-mail ou senha inválidos.")
        elif acao["tipo"] == "cadastro":
            auth_service.cadastrar(acao["nome"], acao["email"], acao["senha"], acao["telefone"])
            login_view.feedback("sucesso", "Conta criada! Vá para a aba Entrar.")
        else:
            st.session_state.user = {"id": None, "nome": "Convidado", "email": "", "perfil": "convidado"}
            st.rerun()
    except ErroNegocio as e:
        login_view.feedback("aviso", str(e))
