# Tests-logiciels-Application-EasyBooking
## Démarrer le serveur

Dans le terminal de VS Code, depuis la racine du dépôt, exécuter ces commandes une par une.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Ouvrir http://127.0.0.1:8000/health dans le navigateur. Le serveur doit répondre avec `{"status":"ok"}`.

La documentation interactive est disponible sur http://127.0.0.1:8000/docs.
