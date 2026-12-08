# EasyBooking

EasyBooking est une application web de gestion des réservations de chambres,
réalisée par le binome (Amal et Sarah) dans le cadre du projet de tests logiciels.

Un utilisateur peut créer un compte, se connecter, consulter les chambres,
vérifier la disponibilité d’un créneau d’une heure et confirmer sa réservation.
Il peut ensuite retrouver ses réservations passées et à venir. MongoDB garantit
qu’un même créneau ne peut être confirmé qu’une seule fois pour une chambre.

## Branches du projet

| Branche | Contenu |
| --- | --- |
| `main` | Présentation du projet et instructions de démarrage. |
| [`Frontend`](https://github.com/Amal632/Tests-logiciels-Application-EasyBooking/tree/Frontend) | Version complète à lancer, avec l’interface et l’API. |
| [`Backend`](https://github.com/Amal632/Tests-logiciels-Application-EasyBooking/tree/Backend) | Code de l’API FastAPI et accès à MongoDB. |

L’interface utilise HTML, CSS et JavaScript. Le serveur repose sur Python,
FastAPI et Uvicorn. MongoDB stocke les comptes, les sessions, les chambres
et les réservations.

## Lancer l’application sur Windows

Prévoir Git, Python 3.12 et un serveur MongoDB local en cours d’exécution.
Dans le terminal PowerShell de VS Code, cloner la branche `Frontend` et
exécuter les commandes suivantes.

```powershell
git clone --branch Frontend https://github.com/Amal632/Tests-logiciels-Application-EasyBooking.git
cd Tests-logiciels-Application-EasyBooking
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv\Scripts\python.exe -m backend.seed_rooms
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Ouvrir [EasyBooking](http://127.0.0.1:8000/) et créer un compte. Les trois
chambres de démonstration sont disponibles après connexion. Pour ouvrir le site
à l’adresse [easybooking.localhost](http://easybooking.localhost/), utiliser
`--port 80` à la place de `--port 8000` si le port 80 est libre.

- [Documentation interactive de l’API](http://127.0.0.1:8000/docs)
- [Vérifier que le serveur répond](http://127.0.0.1:8000/health)
- [Vérifier la connexion à MongoDB](http://127.0.0.1:8000/health/db)

## Tests et livrables

Le plan de test prévoit 40 cas répartis entre quatre catégories : 10 tests
unitaires, 10 tests d’intégration, 10 tests de performance et 10 tests de
sécurité. Le dossier qualité comprendra le plan de test, le code des tests
automatisés, la fiche d’exécution avec ses preuves et le rapport de synthèse.
