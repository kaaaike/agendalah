"""View: telas do cliente. Cada função é um widget/área; o controller decide a ordem e as regras."""
from datetime import date

import streamlit as st

from agenda_lah import config
from agenda_lah.utils import hhmm
from agenda_lah.views import componentes


def menu(paginas):
    return st.sidebar.radio("Menu", paginas)


def escolher_profissional(funcs):
    return st.selectbox("Profissional", [config.ALEATORIO] + list(funcs),
                        format_func=lambda i: "🎲 Profissional aleatório" if i == config.ALEATORIO else funcs[i])


def escolher_servico(servs, chave):
    return st.selectbox("Serviço", list(servs), key=f"srv{chave}",
                        format_func=lambda i: f"{servs[i]['nome']} ({servs[i]['duracao_min']} min)")


def escolher_data(hoje, limite):
    return st.date_input("Data", value=hoje, min_value=hoje, max_value=limite).isoformat()


def escolher_horario(livres):
    return st.selectbox("Horário", livres, format_func=hhmm)


def confirmar():
    return st.button("Confirmar agendamento", type="primary")


def chat(historico, opcoes):
    """Mostra a conversa e os botões de horário. Devolve {'tipo': 'botao'|'texto', ...} ou None."""
    for m in historico:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    for i, (d, _fid, fnome, _sid, t) in enumerate(opcoes):
        if st.button(f"📅 {date.fromisoformat(d):%d/%m} às {hhmm(t)} · {fnome}", key=f"opc{i}"):
            return {"tipo": "botao", "indice": i}
    texto = st.chat_input("Escreva sua mensagem")
    return {"tipo": "texto", "texto": texto} if texto else None


def nova_conversa():
    return st.sidebar.button("Nova conversa")


def meus_agendamentos(proximos, historico, hoje):
    st.subheader("Próximos")
    p1 = componentes.lista_agendamentos(proximos, "mp", hoje)
    st.subheader("Histórico")
    p2 = componentes.lista_agendamentos(historico, "mh", hoje)
    return p1 or p2


def form_consulta():
    """Convidado: número do agendamento + telefone funcionam como 'senha'."""
    num = st.number_input("Número do agendamento", min_value=1, step=1)
    tel = st.text_input("Telefone usado no agendamento")
    return (int(num), tel) if st.button("Buscar") else None
