"""Service: preparação da aplicação (schema, admin, serviços e profissionais iniciais). Idempotente."""
from agenda_lah import config
from agenda_lah.models import catalogo_repo, database
from agenda_lah.services import auth_service


def preparar():
    database.iniciar_banco()
    auth_service.garantir_admin()

    # 1. Garante os serviços iniciais sem duplicar caso já existam
    servicos_existentes = {r["nome"]: r["id"] for r in catalogo_repo.todos_servicos()}
    for nome in config.SERVICOS_INICIAIS:
        if nome not in servicos_existentes:
            catalogo_repo.criar_servico(nome, 30)

    servicos_por_nome = {r["nome"]: r["id"] for r in catalogo_repo.todos_servicos()}

    # 2. Garante os profissionais iniciais sem duplicar em reruns ou reinícios
    profissionais_existentes = {r["nome"]: r["id"] for r in catalogo_repo.todos_profissionais()}
    for nome in config.PROFISSIONAIS_INICIAIS:
        if nome not in profissionais_existentes:
            catalogo_repo.criar_profissional(nome)

    profissionais_por_nome = {r["nome"]: r["id"] for r in catalogo_repo.todos_profissionais()}

    # 3. Garante os vínculos na funcionario_servico sem apagar vínculos existentes de outros serviços
    for prof_nome, lista_servicos in config.PROFISSIONAIS_INICIAIS.items():
        func_id = profissionais_por_nome.get(prof_nome)
        if not func_id:
            continue

        atuais_ids = [s["id"] for s in catalogo_repo.servicos_do_profissional(func_id)]
        novos_ids = [
            servicos_por_nome[s_nome]
            for s_nome in lista_servicos
            if s_nome in servicos_por_nome
        ]

        # Preserva vínculos que já existiam e adiciona os iniciais faltantes
        combinados_ids = list(dict.fromkeys(atuais_ids + novos_ids))
        if combinados_ids != atuais_ids:
            catalogo_repo.definir_vinculos(func_id, combinados_ids)