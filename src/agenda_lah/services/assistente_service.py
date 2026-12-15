"""Service: pipeline do chat — NLTK (intenção) → Groq (extrai pedido) → SQLite (verdade) → Groq (redige).
Sem Streamlit: o estado da conversa (`pedido`) pertence ao controller e entra por parâmetro."""
import json
import re
from datetime import date, datetime, timedelta

from agenda_lah import config
from agenda_lah.models import catalogo_repo
from agenda_lah.services import agenda_service, groq_client, mensagens, nlp
from agenda_lah.utils import normalizar, para_min


def datas_validas(lista, hoje=None):
    hoje = hoje or date.today()
    ok = set()
    for s in lista if isinstance(lista, list) else []:
        try:
            d = date.fromisoformat(str(s))
        except ValueError:
            continue
        if hoje <= d <= hoje + timedelta(config.DIAS_A_FRENTE):
            ok.add(d.isoformat())
    return sorted(ok)


def achar(nome, lista):
    nome = normalizar(nome)
    if not nome:
        return None
    exato = next((x for x in lista if normalizar(x["nome"]) == nome), None)
    return exato or next((x for x in lista if nome in normalizar(x["nome"]) or normalizar(x["nome"]) in nome), None)


def candidatos(nome, lista):
    """Todos os que batem com o nome: 1 = achou, 0 = não existe, 2+ = ambíguo."""
    n = normalizar(nome)
    if not n:
        return []
    exato = [x for x in lista if normalizar(x["nome"]) == n]
    return exato or [x for x in lista if n in normalizar(x["nome"]) or normalizar(x["nome"]) in n]

def servico_aproximado(texto, lista):
    """Casa 'orçamento de obra' com 'Orçamento para empreitar Obra' pelos radicais das palavras (NLTK).
    Só devolve quando há um único vencedor claro; empate ou zero palavras em comum = não adivinha."""
    alvo = nlp.radicais(texto or "")
    placar = sorted(((len(alvo & nlp.radicais(s["nome"])), s["id"], s) for s in lista), key=lambda x: (-x[0], x[1]))
    if placar and placar[0][0] > 0 and (len(placar) == 1 or placar[0][0] > placar[1][0]):
        return placar[0][2]
    return None

def extrair_pedido(texto, servicos, funcs, hoje=None):
    """O LLM só entende o texto (serviço, datas, horário). Quem decide a disponibilidade é o banco."""
    hoje = hoje or date.today()
    sistema = (
        f"Extraia o pedido de agendamento da mensagem. Hoje é {hoje.isoformat()} ({config.DIAS_PT[hoje.weekday()]}). "
        f"Serviços: {[s['nome'] for s in servicos]}. Profissionais: {[f['nome'] for f in funcs]}. "
        'Responda SOMENTE um JSON: {"servico": nome exato da lista ou null, "profissional": nome exato da lista '
        'se corresponder a um único profissional; se o nome citado servir para mais de um ou não estiver na lista, '
        'devolva o nome como o cliente escreveu; null se não citar profissional, '
        '"datas": [datas YYYY-MM-DD citadas, resolvendo "amanhã", "sexta" etc.], '
        '"horario": "HH:MM" em 24h ou null, "aleatorio": true SOMENTE se o cliente disser explicitamente que '
        'aceita qualquer profissional (ex.: "tanto faz", "qualquer um"); se não falar de profissional, false}.')
    achado = re.search(r"\{.*\}", groq_client.perguntar(sistema, texto, json_mode=True), re.S)
    try:
        return json.loads(achado.group()) if achado else {}
    except json.JSONDecodeError:
        return {}


def reescrever(texto, base, dica):
    """O LLM só redige; os fatos vêm da mensagem base (consultada no banco)."""
    sistema = (f"Você é a atendente virtual do {config.APP_NOME} (cabelo, unhas, sobrancelha e micro em sobrancelhas). "
               "Reescreva a MENSAGEM_BASE em português, cordial, com no máximo 2 linhas de texto. Use SOMENTE datas, "
               "horários e profissionais que estão na MENSAGEM_BASE; nunca invente. Copie a lista de horários "
               "exatamente como está, um a um: não agrupe em faixas nem informe intervalos. "
               "Mantenha o telefone se aparecer.")
    return groq_client.perguntar(sistema, f"Cliente disse: {texto}\nIntenção detectada: {dica}\n\nMENSAGEM_BASE:\n{base}")


def responder(texto, pedido, agora=None):
    """Devolve (resposta, botoes). `pedido` acumula o que o cliente já disse entre mensagens."""
    agora = agora or datetime.now()
    intencao = nlp.intencao(texto)
    if intencao == "ligar":
        return f"Claro! Nosso telefone é {config.TELEFONE}.", []
    if intencao == "saudacao" and len(texto.split()) <= 3:
        return "Olá! Diga o serviço, os dias e o horário que prefere e eu confiro a agenda.", []

    servicos = catalogo_repo.servicos_ativos()
    funcs = catalogo_repo.profissionais_ativos()
    try:
        novo = extrair_pedido(texto, servicos, funcs, agora.date())
    except Exception as e:  # falha de rede/chave: o app segue de pé e orienta o cliente
        print(f"[Groq] {type(e).__name__}: {e}")
        causa = f"\n\n`{type(e).__name__}: {str(e)[:200]}`" if config.DEBUG else ""
        return f"Meu assistente está indisponível agora. Use o menu Agendar ou ligue para {config.TELEFONE}.{causa}", []

    # sorteio só com pedido explícito: não deixamos o LLM decidir isso sozinho
    pediu_qualquer = re.search(r"tanto faz|qualquer (um|uma|profissional)|aleat[oó]ri", texto, re.I)
    if novo.get("aleatorio") and (not pedido.get("profissional") or pediu_qualquer):
        pedido["aleatorio"] = True
        pedido.pop("profissional", None)
    for k in ("servico", "profissional", "horario"):
        if novo.get(k):
            pedido[k] = novo[k]
            if k == "profissional":
                pedido["aleatorio"] = False
    if datas_validas(novo.get("datas"), agora.date()):
        pedido["datas"] = datas_validas(novo["datas"], agora.date())

    achados = candidatos(pedido.get("profissional"), funcs)
    if pedido.get("profissional") and len(achados) != 1:
        citado = pedido.pop("profissional")
        if achados:
            return f"Temos mais de um profissional com esse nome: {', '.join(f['nome'] for f in achados)}. Com qual você quer?", []
        return f"Não encontrei {citado}. Nossos profissionais: {', '.join(f['nome'] for f in funcs)}. Com qual você quer?", []
    escolhido = achados[0] if achados else None
        # oferta = só o que faz sentido: serviços do profissional citado, ou os que alguém realiza
    oferta = (catalogo_repo.servicos_do_profissional(escolhido["id"]) if escolhido
              else catalogo_repo.servicos_com_profissional())
    serv = achar(pedido.get("servico"), servicos) or servico_aproximado(pedido.get("servico") or texto, oferta)
    if not serv and escolhido and len(oferta) == 1 and not pedido.get("servico"):
        serv = oferta[0]  # única opção do profissional e o cliente não citou outra: não precisa perguntar
    if serv:
        pedido["servico"] = serv["nome"]  # grava o nome oficial: as próximas mensagens não dependem do LLM acertar
    else:
        if escolhido and not oferta:
            return f"{escolhido['nome']} ainda não tem serviços cadastrados. Ligue para {config.TELEFONE}.", []
        if escolhido:
            return f"Com {escolhido['nome']} temos: {', '.join(s['nome'] for s in oferta)}. Qual você quer?", []
        return f"Qual serviço você quer? Temos: {', '.join(s['nome'] for s in oferta)}.", []
    profs = catalogo_repo.profissionais_do_servico(serv["id"])
    if not profs:
        return f"No momento nenhum profissional atende {serv['nome']}. Ligue para {config.TELEFONE}.", []
    if escolhido:
        if escolhido["id"] not in {p["id"] for p in profs}:
            return f"{escolhido['nome']} não realiza {serv['nome']}. Quem realiza: {', '.join(p['nome'] for p in profs)}.", []
        profs = [escolhido]
    aleatorio = bool(pedido.get("aleatorio")) and not escolhido and len(profs) > 1

    datas = pedido.get("datas") or agenda_service.proximos_dias(7, agora.date())
    horario = para_min(pedido["horario"]) if re.fullmatch(r"\d{1,2}:\d{2}", pedido.get("horario") or "") else None
    status, opcoes = agenda_service.consultar(serv, profs, datas, horario, agora)

    base = mensagens.montar_mensagem(status, serv, opcoes, aleatorio)
    if opcoes:
        base += "\nToque em um horário abaixo para agendar."
    try:
        dica = intencao if intencao in ("ocupado", "sem_horario", "duracao") else "agendar"
        final = reescrever(texto, base, dica)
    except Exception as e:
        print(f"[Groq/redação] {type(e).__name__}: {e}")
        final = base  # sem Groq, a resposta determinística continua correta
    if aleatorio:  # um botão por data/horário; o profissional só é sorteado no clique
        unicos = sorted({(d, t) for d, _, t in opcoes})[:6]
        botoes = [(d, config.ALEATORIO, "profissional aleatório", serv["id"], t) for d, t in unicos]
    else:
        botoes = [(d, p["id"], p["nome"], serv["id"], t) for d, p, t in opcoes[:6]]
    return final, botoes
