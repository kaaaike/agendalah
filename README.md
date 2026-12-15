# Agenda Lah!

Agendamento para salão: Streamlit + SQLite + NLTK + Groq, organizado em MVC.

## Rodar localmente
```
python -m venv .venv && .venv\Scripts\activate      # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env                               # preencha GROQ_API_KEY e ADMIN_SENHA
streamlit run src/app.py
```
Testes: `pip install -r requirements-dev.txt` e `pytest`.

## Estrutura e regra de dependência
`View → Controller → Service → Model` (nunca o contrário). Só **views** e **controllers** importam `streamlit`.

| Camada | Pasta | Responsabilidade |
|---|---|---|
| View | `views/` | Só desenha (`st.*`) e devolve a intenção do usuário |
| Controller | `controllers/` | Fluxo de cada tela e `st.session_state`; chama services |
| Service | `services/` | Regras (agenda, auth, assistente, NLP, Groq); sem Streamlit; testáveis |
| Model | `models/` | Conexão, schema e repositórios; todo SQL mora aqui |

`config.py` é o único módulo que lê variáveis de ambiente. Controllers podem ler repositórios em consultas simples;
qualquer regra de negócio passa por um service.

## Deploy no Render
- Build: `pip install -r requirements.txt`
- Start: `streamlit run src/app.py --server.port $PORT --server.address 0.0.0.0`
- Environment > "Add from .env": cole o `.env.example` e preencha os valores reais.
- O SQLite do plano gratuito é apagado a cada deploy. Para uso real: disco persistente (`DB_PATH` no disco) ou PostgreSQL
  (só `models/` muda).
