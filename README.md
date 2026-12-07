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


## Vérifier MongoDB

Démarrer le service MongoDB sur le PC avant de tester la connexion. Par défaut,
l'API utilise MongoDB à l'adresse `mongodb://127.0.0.1:27017`. Pour utiliser une
autre adresse, définir la variable d'environnement `MONGODB_URI` avant de lancer
le serveur.

Ouvrir http://127.0.0.1:8000/health/db. La route envoie un `ping` à MongoDB et
renvoie `{"status":"ok"}` quand la base répond. Si MongoDB est indisponible,
elle renvoie le code HTTP 503. La route `/health` vérifie le serveur FastAPI.
