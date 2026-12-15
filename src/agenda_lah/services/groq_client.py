"""Service: único ponto de contato com a API do Groq (fácil de trocar ou simular nos testes)."""
from functools import lru_cache

from groq import Groq

from agenda_lah import config


@lru_cache(maxsize=1)
def _cliente():
    return Groq(api_key=config.GROQ_API_KEY) if config.GROQ_API_KEY else None


def perguntar(sistema, usuario, json_mode=False):
    cli = _cliente()
    if cli is None:
        raise RuntimeError("GROQ_API_KEY não definida")
    extra = {"response_format": {"type": "json_object"}} if json_mode else {}
    r = cli.chat.completions.create(
        model=config.MODELO_GROQ, temperature=0.2, **extra,
        messages=[{"role": "system", "content": sistema}, {"role": "user", "content": usuario}])
    return r.choices[0].message.content or ""
