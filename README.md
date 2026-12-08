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

## Créer un compte

Dans `/docs`, ouvrir `POST /register`, cliquer sur **Try it out**, saisir
`username`, `email` et `password`, puis cliquer sur **Execute**.
Le mot de passe doit contenir entre 8 et 128 caractères.

| Code HTTP | Résultat |
| --- | --- |
| 201 | Compte créé. La réponse contient son identifiant, son nom et son e-mail. |
| 422 | Un champ est absent ou invalide. |
| 409 | L’adresse e-mail est déjà utilisée. |
| 503 | La base de données est indisponible. |

Les comptes sont stockés dans la collection `users` de la base `easybooking`.
La variable `MONGODB_DB` permet de choisir une autre base. MongoDB garantit
l’unicité des adresses grâce à un index. Le mot de passe est stocké sous forme
de hachage Argon2id.

## Se connecter et se déconnecter

Dans `/docs`, exécuter `POST /login` avec les champs `email` et `password`.
Le navigateur enregistre le cookie de session, puis le renvoie automatiquement
sur les requêtes vers l’API du même site.

| Route | Résultat |
| --- | --- |
| `POST /login` | `200` et le profil si les identifiants sont corrects. `401` si l’e-mail ou le mot de passe est incorrect. |
| `GET /me` | `200` et le profil avec une session valide. `401` sans session valide. |
| `POST /logout` | `204`. La session est supprimée dans MongoDB et le navigateur efface le cookie. |

Une session est valable 30 jours au maximum et peut être fermée avant cette
date par déconnexion. Les cookies sont `HttpOnly` et `SameSite=Lax`.
En déploiement HTTPS, définir `SESSION_COOKIE_SECURE=1` avant de lancer
le serveur pour que le navigateur n’envoie le cookie que sur HTTPS.


## Consulter les chambres

Pour ajouter trois chambres fictives dans la base de développement, exécuter
cette commande depuis la racine du dépôt. La relancer ne crée aucun doublon.

```powershell
.\.venv\Scripts\python.exe -m backend.seed_rooms
```

Le script utilise les mêmes variables `MONGODB_URI` et `MONGODB_DB` que l’API.
Dans `/docs`, se connecter avec `POST /login`, puis exécuter `GET /rooms`.

La route renvoie une liste triée par nom. Chaque chambre contient un
identifiant `id`, un nom `name` et une capacité `capacity`. La réponse est
`[]` si le catalogue est vide et `401` si la session est absente ou invalide.
La disponibilité pour une date et un créneau ne fait pas partie de cette réponse.


## Vérifier un créneau

Après connexion, exécuter `GET /rooms/{room_id}/availability` depuis `/docs`.
Utiliser un identifiant obtenu avec `GET /rooms` et fournir le paramètre
`start`, par exemple `2030-07-01T14:00:00+02:00` pour 14 h en France métropolitaine à cette date.
L’heure doit inclure son décalage horaire. L’API la convertit en UTC et vérifie
qu’elle commence à une heure pile. Un créneau dure une heure.

La réponse est `{"available":true}` si le créneau est libre et
`{"available":false}` si une réservation existe. La vérification lit la collection
`reservations`, où `room_id` correspond à l’identifiant MongoDB de la chambre et
`start` à sa date de début en UTC. Cette route ne crée aucune réservation.
Elle renvoie `401` sans session, `404` pour une chambre inconnue et `422` pour
une heure invalide.

## Confirmer une réservation

Dans `/docs`, se connecter, choisir une chambre avec `GET /rooms` et vérifier
son créneau avec `GET /rooms/{room_id}/availability`. Pour confirmer le choix,
exécuter `POST /reservations` avec un corps comme celui-ci.

```json
{"room_id":"demo-azur","start":"2030-07-01T14:00:00+02:00"}
```

Le créneau doit être à venir et dure une heure. La réponse `201` contient
l’identifiant de la réservation, la chambre et les heures de début et de fin
en UTC. La réponse est `409` si le créneau est déjà réservé, `404` si la
chambre est inconnue, `422` si l’heure est invalide et `401` sans session.
MongoDB impose une réservation par chambre et heure de début, même si deux
personnes confirment simultanément. La route de disponibilité tient compte
de la réservation dès son enregistrement.

## Voir mes réservations

Après connexion, exécuter `GET /reservations` dans `/docs`. La réponse contient
uniquement les réservations du compte connecté. Chaque résultat indique la
chambre et le début et la fin du créneau, au format ISO 8601 en UTC.

- `upcoming` contient les créneaux à venir et en cours, du plus proche au plus éloigné.
- `past` contient les créneaux terminés, du plus récent au plus ancien.

Un nouveau compte reçoit deux listes vides. Une requête sans session valide
renvoie `401`.

## Utiliser l’interface web

Après avoir démarré le serveur, ouvrir http://127.0.0.1:8000/.
L’inscription et la connexion passent par la même API que `/docs`.
Une fois connecté, recharger la page pour vérifier que la session est reconnue,
puis utiliser **Se déconnecter** pour fermer la session.

Après connexion, le catalogue et **Mes réservations** sont affichés.
Si le catalogue est vide, lancer le script de démonstration indiqué dans
« Consulter les chambres ». Choisir une chambre, saisir la date et l’heure,
puis cliquer sur **Vérifier la disponibilité** et **Confirmer la réservation**.
Le navigateur présente les heures selon le fuseau de l’appareil. Après
confirmation, la réservation apparaît dans **Mes réservations**.


## Exécuter les tests unitaires

Depuis la racine du dépôt, après avoir installé les dépendances du backend :

```powershell
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
.\.venv\Scripts\python.exe -m pytest -v tests/test_unit.py
```

Les identifiants de test correspondent aux cas U01 à U10 du
[plan de test](docs/plan-de-test.md). Ces tests n’exigent ni serveur FastAPI
en cours d’exécution ni connexion à MongoDB.


## Exécuter les tests d’intégration

Démarrer MongoDB en local sur le port 27017 et installer les dépendances de
`tests/requirements.txt`. Playwright utilise Chrome installé sur le PC. Si
Microsoft Edge est disponible, sélectionner ce navigateur avec
`$env:EASYBOOKING_BROWSER_CHANNEL = "msedge"` dans PowerShell.

```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/test_integration.py
```

La suite démarre son propre serveur FastAPI et crée une base MongoDB
temporaire par cas. Elle vérifie les cas I01 à I10 du plan de test.


## Exécuter les tests de sécurité

La suite S01 à S10 réutilise le serveur local, la base temporaire et le
navigateur des tests d’intégration.

```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/test_security.py
```


## Exécuter les tests de performance

Avec MongoDB local démarré, lancer cette suite séparément des autres tests.

```powershell
$env:EASYBOOKING_PERF_REPORT_DIR = "$env:TEMP\easybooking-performance"
.\.venv\Scripts\python.exe -m pytest -v -s tests/test_performance.py
```

Chaque scénario prépare une base temporaire avec 100 chambres, 100 comptes
et 1 000 réservations. Les cinq requêtes d’échauffement sont exclues du p95.
Le dossier indiqué reçoit un fichier JSON par scénario, avec les mesures
individuelles, les statuts HTTP et les erreurs éventuelles.
