"""Service: senhas, login, cadastro, convidado e admin inicial. Sem Streamlit."""
import hashlib
import hmac
import os
import sqlite3

from agenda_lah import config
from agenda_lah.models import usuario_repo
from agenda_lah.services.erros import ErroNegocio
from agenda_lah.utils import apenas_digitos


def hash_senha(senha, salt=None):
    """PBKDF2 com salt: nunca guardamos senha em texto puro."""
    salt = salt or os.urandom(16).hex()
    h = hashlib.pbkdf2_hmac("sha256", senha.encode(), bytes.fromhex(salt), 200_000).hex()
    return f"{salt}${h}"


def confere_senha(senha, guardado):
    salt = guardado.split("$")[0]
    return hmac.compare_digest(hash_senha(senha, salt), guardado)


def login(email, senha):
    """Devolve o usuário (sem o hash) ou None; a mensagem é a mesma para e-mail ou senha errados."""
    u = usuario_repo.por_email((email or "").strip().lower())
    if u and confere_senha(senha or "", u["senha"]):
        return {k: u[k] for k in ("id", "nome", "email", "perfil")}
    return None


def cadastrar(nome, email, senha, telefone=""):
    if not ((nome or "").strip() and "@" in (email or "") and len(senha or "") >= 6):
        raise ErroNegocio("Preencha nome, e-mail válido e senha com 6+ caracteres.")
    try:
        usuario_repo.criar(nome.strip(), email.strip().lower(), hash_senha(senha), apenas_digitos(telefone) or None)
    except sqlite3.IntegrityError:
        raise ErroNegocio("Esse e-mail já está cadastrado.") from None


def criar_convidado(nome, telefone):
    tel = apenas_digitos(telefone)
    if not (nome or "").strip() or len(tel) < 10:
        raise ErroNegocio("Informe seu nome e telefone com DDD no menu lateral para agendar.")
    return usuario_repo.criar_convidado(nome.strip(), tel)


def garantir_admin():
    if not usuario_repo.existe_admin():
        usuario_repo.criar("Administrador", config.ADMIN_EMAIL, hash_senha(config.ADMIN_SENHA), perfil="admin")
