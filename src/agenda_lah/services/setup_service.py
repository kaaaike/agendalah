"""Service: preparação da aplicação (schema, admin, serviços e profissionais iniciais). Idempotente."""
from agenda_lah import config
from agenda_lah.models import catalogo_repo, database
from agenda_lah.services import auth_service

# Mapeamento opcional: chave = nome exato em PROFISSIONAIS_INICIAIS,
# valor = lista de nomes exatos em SERVICOS_INICIAIS (deixe [] se não quiser vincular agora).
VINCULOS_INICIAIS = {
    "Carlinhos - Pedreiro": ["Orçamento de Obra/ Reforma"],
    "Joaquina - Unhas": ["Unhas do pé", "Unhas da mão", "Unhas pé + mão",],
    "João - Barbeiro": ["Barba", "Corte de cabelo (Masculino)"],
    "Maria - Sobrancelhas": ["Sobrancelha", "Sobrancelha de Henna"],
    "Valentina - Cabeleireira": ["Corte de cabelo (Feminino)"],
}


def preparar():
    database.iniciar_banco()
    auth_service.garantir_admin()

    servicos_existentes = {r["nome"]: r["id"] for r in catalogo_repo.todos_servicos()}
    for nome, duracao in config.SERVICOS_INICIAIS.items():
        if nome not in servicos_existentes:
            catalogo_repo.criar_servico(nome, duracao)

    servicos_por_nome = {r["nome"]: r["id"] for r in catalogo_repo.todos_servicos()}

    profissionais_existentes = {r["nome"]: r["id"] for r in catalogo_repo.todos_profissionais()}
    for nome in config.PROFISSIONAIS_INICIAIS:
        if nome not in profissionais_existentes:
            catalogo_repo.criar_profissional(nome)

    profissionais_por_nome = {r["nome"]: r["id"] for r in catalogo_repo.todos_profissionais()}

    for prof_nome, lista_servicos in VINCULOS_INICIAIS.items():
        func_id = profissionais_por_nome.get(prof_nome)
        if not func_id:
            continue

        atuais_ids = [s["id"] for s in catalogo_repo.servicos_do_profissional(func_id)]
        novos_ids = [
            servicos_por_nome[s_nome]
            for s_nome in lista_servicos
            if s_nome in servicos_por_nome
        ]
        combinados_ids = list(dict.fromkeys(atuais_ids + novos_ids))
        if combinados_ids != atuais_ids:
            catalogo_repo.definir_vinculos(func_id, combinados_ids)