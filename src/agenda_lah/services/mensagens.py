"""Service: textos para o cliente. Funções puras; são a "fonte da verdade" das respostas."""
from datetime import date

from agenda_lah import config
from agenda_lah.utils import br, hhmm


def resumo(opcoes, limite=8, anonimo=False, max_horas=8):
    """Agrupa horários por dia/profissional; no modo aleatório não revela o profissional."""
    grupos = {}
    for d, p, t in opcoes:
        grupos.setdefault((d, "" if anonimo else p["nome"]), set()).add(t)
    linhas = []
    for (d, nome), horas in list(grupos.items())[:limite]:
        dt = date.fromisoformat(d)
        quem = f" — {nome}" if nome else ""
        horas = sorted(horas)
        resto = f" (+{len(horas) - max_horas})" if len(horas) > max_horas else ""
        linhas.append(f"- {config.DIAS_PT[dt.weekday()][:3]} {dt:%d/%m}{quem}: "
                      f"{', '.join(hhmm(h) for h in horas[:max_horas])}{resto}")
    return "\n".join(linhas)


def montar_mensagem(status, serv, opcoes, anonimo=False):
    """Resposta por tipo de caso. Sem alternativa → telefone da empresa."""
    base = {
        "ok": f"Tenho estes horários para {serv['nome']} ({serv['duracao_min']} min):",
        "ocupado": f"Esse horário não está livre nessa(s) data(s), mas para {serv['nome']} tenho:",
        "nao_cabe": f"{serv['nome']} leva {serv['duracao_min']} min e as lacunas livres nas datas pedidas são menores que isso.",
        "sem_horario": "Não há horários livres nas datas pedidas.",
        "encerrado": "O expediente de hoje já encerrou.",
    }[status]
    if not opcoes:
        return f"{base}\nPara resolver por telefone, ligue para {config.TELEFONE}."
    alternativa = status in ("nao_cabe", "sem_horario", "encerrado")
    extra = "\nAs próximas opções disponíveis são:" if alternativa else ""
    lista = resumo(opcoes, 3, anonimo, 6) if alternativa else resumo(opcoes, anonimo=anonimo)
    return f"{base}{extra}\n{lista}"


def texto_detalhes(a):
    d = date.fromisoformat(a["data"])
    aviso = ("\n\nGuarde o protocolo: com ele ou com seu telefone você consulta, e com o telefone você também cancela, "
             "em *Consultar/cancelar*.") if a["perfil_cliente"] == "convidado" else ""
    return (f"**Agendamento confirmado (protocolo {a['id']})**\n\n"
            f"- Cliente: {a['cliente']}\n- Profissional: {a['profissional']}\n"
            f"- Serviço: {a['servico']} ({a['duracao_min']} min)\n"
            f"- Data: {config.DIAS_PT[d.weekday()]}, {br(a['data'])}\n"
            f"- Horário: {hhmm(a['inicio_min'])} às {hhmm(a['fim_min'])}" + aviso)
