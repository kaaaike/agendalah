"""Service: preparação da aplicação (schema, admin, serviços e profissionais iniciais). Idempotente."""

from agenda_lah import config
from agenda_lah.models import catalogo_repo, database
from agenda_lah.services import auth_service


def preparar():
    database.iniciar_banco()
    auth_service.garantir_admin()

    if catalogo_repo.contar_servicos() == 0:
        for nome in config.SERVICOS_INICIAIS:
            catalogo_repo.criar_servico(nome, 30)

    existentes_func = {r["nome"] for r in database.q("SELECT nome FROM funcionarios")}
    for nome in config.PROFISSIONAIS_INICIAIS:
        if nome not in existentes_func:
            database.run("INSERT INTO funcionarios(nome) VALUES(?)", (nome,))

    funcs = {r["nome"]: r["id"] for r in database.q("SELECT id, nome FROM funcionarios")}
    servs = {r["nome"]: r["id"] for r in database.q("SELECT id, nome FROM servicos")}

    for prof_nome, lista_servicos in config.PROFISSIONAIS_INICIAIS.items():
        fid = funcs.get(prof_nome)
        if not fid:
            continue
        for serv_nome in lista_servicos:
            sid = servs.get(serv_nome)
            if sid:
                database.run(
                    "INSERT OR IGNORE INTO funcionario_servico(funcionario_id, servico_id) VALUES(?,?)",
                    (fid, sid),
                )