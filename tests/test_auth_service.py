import pytest

from agenda_lah import config
from agenda_lah.services import auth_service as auth
from agenda_lah.services.erros import ErroNegocio


def test_cadastro_login_e_email_duplicado(salao):
    auth.cadastrar("Maria", "Maria@x.com", "segredo1", "(11) 98888-7777")
    assert auth.login("maria@x.com", "segredo1")["nome"] == "Maria"
    assert auth.login("maria@x.com", "errada") is None
    with pytest.raises(ErroNegocio):
        auth.cadastrar("Outra", "maria@x.com", "segredo1")


def test_cadastro_valida_campos(salao):
    with pytest.raises(ErroNegocio):
        auth.cadastrar("", "sem-arroba", "123")


def test_convidado_exige_nome_e_telefone_e_nao_faz_login(salao):
    with pytest.raises(ErroNegocio):
        auth.criar_convidado("Zé", "123")
    assert auth.criar_convidado("Zé", "(11) 99999-8888")
    assert auth.login("convidado@local", "!") is None


def test_admin_inicial_existe(salao):
    assert auth.login(config.ADMIN_EMAIL, config.ADMIN_SENHA)["perfil"] == "admin"
