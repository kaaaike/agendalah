"""Model: conexão, schema e migração. Único lugar que conhece o SQLite."""
import sqlite3
from pathlib import Path

from agenda_lah import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios(
    id INTEGER PRIMARY KEY, nome TEXT NOT NULL, email TEXT UNIQUE NOT NULL,
    senha TEXT NOT NULL, perfil TEXT NOT NULL DEFAULT 'cliente', telefone TEXT);
CREATE TABLE IF NOT EXISTS funcionarios(
    id INTEGER PRIMARY KEY, nome TEXT NOT NULL, ativo INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS servicos(
    id INTEGER PRIMARY KEY, nome TEXT NOT NULL,
    duracao_min INTEGER NOT NULL DEFAULT 30, ativo INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS funcionario_servico(
    funcionario_id INTEGER, servico_id INTEGER, PRIMARY KEY(funcionario_id, servico_id));
CREATE TABLE IF NOT EXISTS agendamentos(
    id INTEGER PRIMARY KEY, cliente_id INTEGER NOT NULL, funcionario_id INTEGER NOT NULL,
    servico_id INTEGER NOT NULL, data TEXT NOT NULL, inicio_min INTEGER NOT NULL,
    fim_min INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'confirmado', criado_em TEXT NOT NULL,
    motivo_cancelamento TEXT, cancelado_em TEXT);
"""
COLUNAS_NOVAS = (("usuarios", "telefone"), ("agendamentos", "motivo_cancelamento"),
                 ("agendamentos", "cancelado_em"))  # migra bancos criados em versões antigas


def conectar():
    # Lê config.DB_PATH a cada chamada (testes trocam o caminho). Autocommit: a transação
    # explícita só existe onde a corrida importa (agendamento_repo.inserir_sem_conflito).
    Path(config.DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DB_PATH, isolation_level=None)
    con.row_factory = sqlite3.Row
    return con


def buscar(sql, params=()):
    con = conectar()
    try:
        return con.execute(sql, params).fetchall()
    finally:
        con.close()


def executar(sql, params=()):
    con = conectar()
    try:
        return con.execute(sql, params).lastrowid
    finally:
        con.close()


def iniciar_banco():
    con = conectar()
    con.executescript(SCHEMA)
    con.close()
    for tabela, col in COLUNAS_NOVAS:
        if col not in {r["name"] for r in buscar(f"PRAGMA table_info({tabela})")}:
            executar(f"ALTER TABLE {tabela} ADD COLUMN {col} TEXT")
