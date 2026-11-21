"""
wsgi.py — Punto de entrada de la aplicación.

    flask run            (lee FLASK_APP de .flaskenv)
    python wsgi.py       (alternativa)
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
