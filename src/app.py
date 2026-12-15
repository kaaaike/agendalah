"""Entrypoint do Streamlit: `streamlit run src/app.py`. Só delega ao controller principal."""
from agenda_lah.controllers import app_controller

app_controller.main()
