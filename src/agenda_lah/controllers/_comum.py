"""Controller: peças compartilhadas entre os controllers."""
import streamlit as st

from agenda_lah.services import agenda_service
from agenda_lah.services.erros import ErroNegocio
from agenda_lah.views import componentes


def tratar_cancelamento(pedido, linhas, restringir):
    """`pedido` = (id, motivo) vindo da view. Cliente só cancela o que é dele (restringir=True)."""
    if not pedido:
        return
    ag_id, motivo = pedido
    dono = next((a["cliente_id"] for a in linhas if a["id"] == ag_id), None) if restringir else None
    try:
        agenda_service.cancelar(ag_id, motivo, dono)
    except ErroNegocio as e:
        componentes.aviso(str(e))
        return
    st.rerun()
