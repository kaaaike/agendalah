"""Model: agendamentos. A agenda só considera status 'confirmado'; cancelar reabre a vaga."""
from agenda_lah.models.database import buscar, conectar, executar

SQL_LISTA = """SELECT a.id, a.cliente_id, a.data, a.inicio_min, a.fim_min, a.status, a.motivo_cancelamento,
               f.nome AS profissional, s.nome AS servico, u.nome AS cliente, u.telefone
               FROM agendamentos a JOIN funcionarios f ON f.id=a.funcionario_id
               JOIN servicos s ON s.id=a.servico_id JOIN usuarios u ON u.id=a.cliente_id
               WHERE """


def ocupados(func_id, dia):
    return buscar("""SELECT inicio_min, fim_min FROM agendamentos
                     WHERE funcionario_id=? AND data=? AND status='confirmado' ORDER BY inicio_min""",
                  (func_id, dia))


def inserir_sem_conflito(cliente_id, func_id, serv_id, dia, inicio, fim, criado_em):
    """Checa conflito e insere na mesma transação; devolve o id ou None se o horário foi tomado."""
    con = conectar()
    try:
        con.execute("BEGIN IMMEDIATE")  # trava escrita: dois clientes não pegam a mesma lacuna
        conflito = con.execute(
            """SELECT 1 FROM agendamentos WHERE funcionario_id=? AND data=? AND status='confirmado'
               AND inicio_min < ? AND fim_min > ?""", (func_id, dia, fim, inicio)).fetchone()
        if conflito:
            con.execute("ROLLBACK")
            return None
        cur = con.execute(
            """INSERT INTO agendamentos(cliente_id, funcionario_id, servico_id, data, inicio_min, fim_min, criado_em)
               VALUES(?,?,?,?,?,?,?)""", (cliente_id, func_id, serv_id, dia, inicio, fim, criado_em))
        con.execute("COMMIT")
        return cur.lastrowid
    except Exception:
        if con.in_transaction:
            con.execute("ROLLBACK")
        raise
    finally:
        con.close()


def cancelar(ag_id, motivo, quando, cliente_id=None):
    """cliente_id=None é o admin; com id, só cancela se o agendamento for desse cliente."""
    executar("""UPDATE agendamentos SET status='cancelado', motivo_cancelamento=?, cancelado_em=?
                WHERE id=? AND status='confirmado' AND (? IS NULL OR cliente_id=?)""",
             (motivo, quando, ag_id, cliente_id, cliente_id))


def detalhes(ag_id):
    return buscar("""SELECT a.*, f.nome AS profissional, s.nome AS servico, s.duracao_min, u.nome AS cliente,
                     u.perfil AS perfil_cliente
                     FROM agendamentos a JOIN funcionarios f ON f.id=a.funcionario_id
                     JOIN servicos s ON s.id=a.servico_id JOIN usuarios u ON u.id=a.cliente_id
                     WHERE a.id=?""", (ag_id,))[0]


def do_dia(dia):
    return buscar(SQL_LISTA + "a.data=? ORDER BY f.nome, a.inicio_min", (dia,))


def do_cliente(cliente_id):
    return buscar(SQL_LISTA + "a.cliente_id=? ORDER BY a.data DESC, a.inicio_min DESC", (cliente_id,))


def por_telefone_convidado(telefone):
    """Todos os agendamentos de convidados com esse telefone (cada reserva cria um registro de convidado)."""
    return buscar(SQL_LISTA + "u.telefone=? AND u.perfil='convidado' ORDER BY a.data, a.inicio_min", (telefone,))


def por_protocolo_convidado(protocolo):
    return buscar(SQL_LISTA + "a.id=? AND u.perfil='convidado'", (protocolo,))