"""Web entry point for hosting (Vercel). Locally, `streamlit run app.py` still works."""
from streamlit.starlette import App

app = App("app.py")
