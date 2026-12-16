"""Model: profissionais, serviços e quem faz o quê. Desativa em vez de apagar (preserva histórico)."""
from agenda_lah.models.database import buscar, conectar, executar


def profissionais_ativos():
    return buscar("SELECT * FROM funcionarios WHERE ativo=1 ORDER BY nome")


def servicos_ativos():
    return buscar("SELECT * FROM servicos WHERE ativo=1 ORDER BY nome")


def profissional(func_id):
    return buscar("SELECT * FROM funcionarios WHERE id=?", (func_id,))


def servico(serv_id):
    rows = buscar("SELECT * FROM servicos WHERE id=?", (serv_id,))
    return rows[0] if rows else None


def contar_servicos():
    return buscar("SELECT COUNT(*) AS n FROM servicos")[0]["n"]


def criar_profissional(nome):
    return executar("INSERT INTO funcionarios(nome) VALUES(?)", (nome,))


def desativar_profissional(func_id):
    executar("UPDATE funcionarios SET ativo=0 WHERE id=?", (func_id,))


def criar_servico(nome, duracao_min):
    return executar("INSERT INTO servicos(nome, duracao_min) VALUES(?,?)", (nome, duracao_min))


def desativar_servico(serv_id):
    executar("UPDATE servicos SET ativo=0 WHERE id=?", (serv_id,))


def profissionais_do_servico(serv_id):
    return buscar("""SELECT f.* FROM funcionarios f JOIN funcionario_servico fs ON fs.funcionario_id=f.id
                     WHERE fs.servico_id=? AND f.ativo=1 ORDER BY f.nome""", (serv_id,))


def servicos_do_profissional(func_id):
    return buscar("""SELECT s.* FROM servicos s JOIN funcionario_servico fs ON fs.servico_id=s.id
                     WHERE fs.funcionario_id=? AND s.ativo=1 ORDER BY s.nome""", (func_id,))


def servicos_com_profissional():
    """Serviços que pelo menos um profissional ativo realiza (base do modo aleatório)."""
    return buscar("""SELECT DISTINCT s.* FROM servicos s
                     JOIN funcionario_servico fs ON fs.servico_id=s.id
                     JOIN funcionarios f ON f.id=fs.funcionario_id
                     WHERE s.ativo=1 AND f.ativo=1 ORDER BY s.nome""")


def definir_vinculos(func_id, servico_ids):
    """Substitui os serviços do profissional de forma atômica (ou tudo, ou nada)."""
    con = conectar()
    try:
        con.execute("BEGIN")
        con.execute("DELETE FROM funcionario_servico WHERE funcionario_id=?", (func_id,))
        con.executemany("INSERT INTO funcionario_servico VALUES(?,?)", [(func_id, s) for s in servico_ids])
        con.execute("COMMIT")
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()

def todos_profissionais():
    return buscar("SELECT * FROM funcionarios ORDER BY nome")


def todos_servicos():
    return buscar("SELECT * FROM servicos ORDER BY nome")