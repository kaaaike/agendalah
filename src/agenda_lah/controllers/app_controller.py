"""Controller principal: configura a página, prepara o banco e roteia por perfil."""
import streamlit as st

from agenda_lah import config
from agenda_lah.controllers import admin_controller, auth_controller, cliente_controller
from agenda_lah.services import setup_service
from agenda_lah.views import componentes


@st.cache_resource
def _preparar():
    setup_service.preparar()  # schema, admin e serviços iniciais: uma vez por processo
    return True


def main():
    st.set_page_config(page_title=config.APP_NOME, page_icon=str(config.ASSETS / "favicon.png"))
    _preparar()
    componentes.marca()
    user = st.session_state.get("user")
    if not user:
        return auth_controller.tela_login()
    if componentes.sidebar_usuario(user):
        st.session_state.clear()
        st.rerun()
    if user["perfil"] == "admin":
        admin_controller.painel()
    else:
        cliente_controller.painel(user)
