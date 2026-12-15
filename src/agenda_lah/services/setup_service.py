"""Service: preparação da aplicação (schema, admin e serviços iniciais). Idempotente."""
from agenda_lah import config
from agenda_lah.models import catalogo_repo, database
from agenda_lah.services import auth_service


def preparar():
    database.iniciar_banco()
    auth_service.garantir_admin()
    if catalogo_repo.contar_servicos() == 0:
        for nome in config.SERVICOS_INICIAIS:
            catalogo_repo.criar_servico(nome, 30)
