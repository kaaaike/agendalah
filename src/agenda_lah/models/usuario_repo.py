"""Model: acesso à tabela usuarios (inclui convidados, que são registros leves sem login)."""
import uuid

from agenda_lah.models.database import buscar, executar


def criar(nome, email, senha_hash, telefone=None, perfil="cliente"):
    return executar("INSERT INTO usuarios(nome,email,senha,perfil,telefone) VALUES(?,?,?,?,?)",
                    (nome, email, senha_hash, perfil, telefone))


def criar_convidado(nome, telefone):
    # e-mail único fictício e senha inválida ("!"): convidado nunca consegue fazer login
    return criar(nome, f"convidado-{uuid.uuid4().hex}@local", "!", telefone, "convidado")


def por_email(email):
    rows = buscar("SELECT * FROM usuarios WHERE email=? AND perfil!='convidado'", (email,))
    return rows[0] if rows else None


def existe_admin():
    return bool(buscar("SELECT 1 FROM usuarios WHERE perfil='admin'"))
