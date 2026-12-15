"""Funções puras de apoio (sem I/O, sem Streamlit)."""
import re
import unicodedata
from datetime import date


def hhmm(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def para_min(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)


def br(iso):
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def apenas_digitos(s):
    return re.sub(r"\D", "", s or "")


def normalizar(s):
    """Minúsculas e sem acento: 'João' e 'Joao' viram a mesma coisa."""
    s = unicodedata.normalize("NFKD", (s or "").casefold().strip())
    return "".join(c for c in s if not unicodedata.combining(c))
