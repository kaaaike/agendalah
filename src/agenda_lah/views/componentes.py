"""View: componentes compartilhados. Só desenha (st.*) e devolve a intenção do usuário."""
import streamlit as st

from agenda_lah import config
from agenda_lah.utils import br, hhmm


def aviso(msg):
    st.warning(msg)


def erro(msg):
    st.error(msg)


def sucesso(msg):
    st.success(msg)


def info(msg):
    st.info(msg)


def marca():
    """Logo no topo/lateral em todas as telas."""
    st.logo(str(config.ASSETS / "logo_horizontal.png"), icon_image=str(config.ASSETS / "favicon.png"))


def sidebar_usuario(user):
    """Dados do usuário na lateral; devolve True se clicou em Sair."""
    with st.sidebar:
        st.write(f"👤 {user['nome']} ({user['perfil']})")
        if user["perfil"] == "convidado":  # dados mínimos para agendar sem conta
            st.text_input("Seu nome", key="g_nome")
            st.text_input("Telefone com DDD", key="g_tel")
        return st.button("Sair")


def titulo(texto):
    st.header(texto)


def lista_agendamentos(linhas, prefixo, hoje, privado=False, pode_cancelar=True):
    """Lista com botão de cancelar (motivo obrigatório). Devolve (id, motivo) quando confirmam."""
    if not linhas:
        st.info("Nenhum agendamento.")
    pedido = None
    for a in linhas:
        c1, c2 = st.columns([5, 1])
                # privado (busca pública do convidado): só o primeiro nome e sem telefone
        tel = f" · 📞 {a['telefone']}" if a["telefone"] and not privado else ""
        cliente = a["cliente"].split()[0] if privado else a["cliente"]
        marca_ = " · ❌ cancelado" if a["status"] == "cancelado" else ""
        c1.write(f"**protocolo {a['id']} · {br(a['data'])} {hhmm(a['inicio_min'])}–{hhmm(a['fim_min'])}** · "
                 f"{a['profissional']} · {a['servico']} · {cliente}{tel}{marca_}")
        if a["motivo_cancelamento"]:
            c1.caption(f"Motivo do cancelamento: {a['motivo_cancelamento']}")
            if pode_cancelar and a["status"] == "confirmado" and a["data"] >= hoje:
                with c2.popover("Cancelar"):
                    motivo = st.text_area("Motivo do cancelamento (obrigatório)", key=f"mt{prefixo}{a['id']}")
                if st.button("Confirmar cancelamento", key=f"ok{prefixo}{a['id']}"):
                    pedido = (a["id"], motivo)
    return pedido
