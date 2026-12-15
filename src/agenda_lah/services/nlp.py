"""Service: PLN com NLTK (tokenização, stopwords, stemmer RSLP) para detectar a intenção."""
from functools import lru_cache

import nltk
from nltk.corpus import stopwords
from nltk.stem import RSLPStemmer
from nltk.tokenize import RegexpTokenizer

INTENCOES = {  # palavras-chave por intenção; comparadas por radical (stem)
    "ligar": "telefone ligar ligação contato atendente whatsapp humano",
    "saudacao": "oi olá bom dia boa tarde boa noite",
    "duracao": "demora demorado duração tempo cabe lacuna longo",
    "ocupado": "ocupado ocupada reservado marcado indisponível",
    "sem_horario": "lotado lotada cheia vaga esgotado",
}


@lru_cache(maxsize=1)
def carregar():
    for pacote in ("stopwords", "rslp"):
        nltk.download(pacote, quiet=True)
    # mantém negações/intensificadores, que carregam significado nas reclamações
    stop = set(stopwords.words("portuguese")) - {"não", "sem", "nem", "já", "muito", "mais"}
    return stop, RSLPStemmer(), RegexpTokenizer(r"\w+")


@lru_cache(maxsize=512)
def radicais(texto):
    stop, stem, tok = carregar()
    return frozenset(stem.stem(t) for t in tok.tokenize(texto.lower()) if t not in stop)


def intencao(texto):
    rad = radicais(texto)
    placar = {k: len(rad & radicais(frase)) for k, frase in INTENCOES.items()}
    melhor = max(placar, key=placar.get)
    return melhor if placar[melhor] else "agendar"
