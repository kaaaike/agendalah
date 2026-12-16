"""Configuração central: ambiente e constantes de negócio.
Único módulo que lê variáveis de ambiente; os demais importam daqui (e os testes podem sobrescrever)."""
import os
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # .env local; no Render as variáveis vêm do painel
os.environ.setdefault("TZ", "America/Sao_Paulo")  # servidores rodam em UTC: sem isso "hoje" sai errado
if hasattr(time, "tzset"):  # no Windows não existe e não é necessário
    time.tzset()

ASSETS = Path(__file__).resolve().parent / "assets"
APP_NOME = "Agenda Lah!"

# ── ambiente
DEBUG = os.environ.get("DEBUG", "1") == "1"  # mostra causas técnicas; use 0 em produção
TELEFONE = os.environ.get("ATENDIMENTO_TELEFONE", "(11) 99999-9999")
DB_PATH = os.environ.get("DB_PATH", "data/agenda_lah.db")
ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@salao.com")
ADMIN_SENHA = os.environ.get("ADMIN_SENHA", "admin123")
ADMIN_SENHA_PADRAO = "ADMIN_SENHA" not in os.environ
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")  # nunca no código
MODELO_GROQ = "openai/gpt-oss-120b"

# ── regras de negócio
ABERTURA, FECHAMENTO, PASSO = 9 * 60, 18 * 60, 30  # expediente em minutos; grade de 30 min
DIAS_ABERTOS = {0, 1, 2, 3, 4, 5}                    # seg–sáb
DIAS_A_FRENTE = 60
MOTIVO_MIN = 5  # tamanho mínimo do motivo de cancelamento
ALEATORIO = 0   # id fictício de "Profissional aleatório"
DIAS_PT = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
SERVICOS_INICIAIS = (
    "Corte de cabelo (masculino)",
    "Barba",
    "Corte de cabelo (Feminino)",
    "Unhas do pé",
    "Unhas da mão",
    "Sobrancelha",
    "Pedreiro",
    "Unhas",
    "Sobrancelhas",
    "Cabeleireira",
)  # 30 min cada

PROFISSIONAIS_INICIAIS = {
    "Carlinhos": ["Pedreiro"],
    "Joaquina": ["Unhas"],
    "João": ["Barba"],
    "Maria": ["Sobrancelhas"],
    "Maria Sobrancelhas": ["Sobrancelhas"],
    "Valentina": ["Cabeleireira"],
}