# Plan de test EasyBooking

## Périmètre et environnement

Version de référence : branche `Frontend`, commit `14998ec`. Le parcours
couvert va de la création du compte à la consultation de ses réservations.
Il inclut la session, le catalogue, les créneaux, la confirmation et les erreurs
principales. Les fonctions facultatives d’annulation et de filtrage sont hors
périmètre.

Exécuter les essais sur un serveur FastAPI local, avec MongoDB local et une
base dédiée dont le nom commence par `easybooking_test_`. Définir
`MONGODB_DB` avant le démarrage du serveur. Lancer les tests navigateur dans
Chrome avec un profil isolé. Relever le commit testé, la date, les versions
de Python, MongoDB et Chrome, le système, le processeur et la mémoire.
La procédure de démarrage figure dans le README.

### Données et exécution

- Charger les trois chambres de démonstration, Azur (2), Lilas (4) et Terracotta (6).
- Utiliser des adresses fictives en `example.com`. Créer deux comptes distincts
  A et B quand un cas compare des utilisateurs.
- Calculer les créneaux relativement à l’heure d’exécution. Choisir une heure
  pile en UTC à J+2 pour un créneau futur. Les cas qui nécessitent un créneau
  passé ou en cours préparent directement les documents dans la base de test.
- Réinitialiser les données de chaque cas ou attribuer des identifiants uniques.
  Nettoyer uniquement la base temporaire créée pour l’exécution.
- Exécuter d’abord les unitaires, puis l’intégration et la sécurité. Lancer les
  mesures de performance séparément, sans autre suite active.

## Tests unitaires

| ID | Action avec données de test | Résultat attendu |
| --- | --- | --- |
| U01 | Valider une inscription avec ` Amal@Example.com `. | Le modèle produit `amal@example.com`. |
| U02 | Valider une inscription avec `amal.example.com`. | Le modèle signale une adresse invalide. |
| U03 | Valider le nom d’utilisateur `  Amal  `. | Le nom devient `Amal`. |
| U04 | Valider un nom composé de trois espaces. | Le modèle refuse le nom vide après normalisation. |
| U05 | Valider un mot de passe de 7 caractères. | Le modèle le refuse. |
| U06 | Valider un mot de passe de 8 caractères. | Le modèle l’accepte. |
| U07 | Valider un mot de passe de 129 caractères. | Le modèle le refuse. |
| U08 | Convertir un début `2030-07-01T14:00:00+02:00`. | La fonction renvoie `12:00:00` en UTC. |
| U09 | Convertir un début à `12:15:00Z`. | La fonction refuse le créneau avec une erreur `422`. |
| U10 | Convertir un début à `12:00:01Z`. | La fonction refuse le créneau avec une erreur `422`. |

## Tests d’intégration

| ID | Action avec données de test | Résultat attendu |
| --- | --- | --- |
| I01 | Appeler `/health` et `/health/db` avec MongoDB connecté. | Les deux routes renvoient `200` et un état `ok`. |
| I02 | Depuis Chrome, créer un compte avec un formulaire valide. | L’API renvoie `201`, un compte est enregistré et l’interface affiche la réussite. |
| I03 | Tenter une seconde inscription avec la même adresse en majuscules. | L’API renvoie `409` et la base contient un seul compte pour l’adresse. |
| I04 | Se connecter depuis Chrome puis recharger la page. | Le profil reste visible et la session est reconnue. |
| I05 | Depuis une session ouverte, charger les chambres de démonstration. | Les trois noms et les capacités correspondantes sont affichés. |
| I06 | Vérifier un créneau libre, le confirmer dans l’interface, puis le vérifier à nouveau. | La réservation est confirmée, apparaît dans l’historique et le créneau est désormais occupé. |
| I07 | Confirmer simultanément le même créneau de la même chambre depuis deux comptes. | Un appel renvoie `201`, l’autre `409`, et une seule réservation est enregistrée. |
| I08 | Réserver la même chambre à deux heures consécutives. | Les deux confirmations réussissent. |
| I09 | Préparer deux créneaux terminés, un en cours et deux à venir pour le même compte. Charger l’historique. | Les créneaux terminés sont triés du plus récent au plus ancien. Les trois autres sont triés par début croissant. |
| I10 | Tenter de confirmer un créneau passé, puis un créneau futur pour une chambre inconnue. | L’API renvoie respectivement `422` et `404`. Aucune réservation n’est créée. |

## Tests de performance

Exécuter en HTTP local avec un processus Uvicorn, un délai maximal de 10 s par
requête et une base contenant 100 chambres, 100 comptes et 1 000 réservations.
Répartir l’historique parmi les comptes et prévoir un compte avec 100
réservations pour P07 et P08. Ouvrir les sessions avant de chronométrer les
lectures et les confirmations. Préparer les jeux de données avant chaque lot.
Pour les créations, utiliser une adresse ou un couple chambre-créneau distinct
par requête, y compris pendant l’échauffement.

Effectuer cinq requêtes d’échauffement par scénario, puis mesurer le nombre
indiqué dans le tableau. La concurrence correspond au nombre maximal de
requêtes simultanées. Calculer le 95e percentile (p95) à partir des temps
complets vus par le client, en prenant la valeur de rang supérieur ou égal à
95 % de l’échantillon trié. Relever aussi le nombre de succès, les délais
dépassés et les autres erreurs. Chaque cas exige 100 % des statuts attendus.
Les seuils sont des critères de recette locaux établis avant les mesures.

| ID | Route et condition | Requêtes | Concurrence | Statut | p95 maximal |
| --- | --- | ---: | ---: | ---: | ---: |
| P01 | `GET /health` | 50 | 1 | 200 | 150 ms |
| P02 | `GET /health/db` | 50 | 5 | 200 | 350 ms |
| P03 | `GET /rooms` avec 100 chambres | 50 | 1 | 200 | 350 ms |
| P04 | `GET /rooms` avec 100 chambres | 100 | 10 | 200 | 900 ms |
| P05 | `GET /rooms/{id}/availability` sur des créneaux libres | 50 | 1 | 200 | 350 ms |
| P06 | `GET /rooms/{id}/availability` sur des créneaux occupés | 100 | 10 | 200 | 900 ms |
| P07 | `GET /reservations` pour un compte ayant 100 réservations | 50 | 1 | 200 | 500 ms |
| P08 | `GET /reservations` pour un compte ayant 100 réservations | 100 | 10 | 200 | 1 200 ms |
| P09 | `POST /register` avec des comptes distincts | 30 | 4 | 201 | 2 000 ms |
| P10 | `POST /reservations` sur des créneaux distincts | 50 | 8 | 201 | 1 200 ms |

## Tests de sécurité

Les contrôles portent sur l’authentification, les sessions, l’isolation des
comptes et la protection des données de la base locale.

| ID | Action avec données de test | Résultat attendu |
| --- | --- | --- |
| S01 | Consulter `GET /rooms` sans cookie. | L’accès est refusé avec `401`. |
| S02 | Envoyer une confirmation valide sans cookie. | L’API renvoie `401` et la base ne contient aucune nouvelle réservation. |
| S03 | Demander `GET /reservations` sans session. | L’API renvoie `401` sans données de réservation. |
| S04 | Créer une réservation avec A puis consulter l’historique avec B. | La réservation de A est absente des résultats de B. |
| S05 | Comparer les échecs de connexion pour un compte inconnu et un mauvais mot de passe. | Même code `401` et même message. Aucun cookie de session n’est créé. |
| S06 | Inspecter la réponse de connexion et le cookie dans un navigateur local. | Le cookie est `HttpOnly`, `SameSite=Lax` et sa durée maximale est 30 jours. |
| S07 | Consulter le document MongoDB d’un compte créé via l’API. | Un hachage Argon2id vérifiable est présent. Le mot de passe en clair est absent. |
| S08 | Se déconnecter et rappeler une route protégée avec le jeton de test de la session fermée. | L’API renvoie `401` et la session est absente de la base. |
| S09 | Préparer une session dont la date d’expiration est passée et tenter d’accéder au profil. | L’API renvoie `401`, même si le document existe encore dans MongoDB. |
| S10 | Envoyer une inscription invalide avec un mot de passe fictif et une adresse mal formée. | La réponse `422` ne contient ni le mot de passe fourni ni un champ renvoyant la saisie brute. |

## Fiche d’exécution et critères de recette

Pour chaque exécution, conserver l’ID du cas, le commit, les données utilisées,
la commande ou les étapes, le résultat observé, le statut et le lien vers la
preuve. Utiliser les statuts **Réussi**, **Échoué**, **Bloqué** ou **À exécuter**.
Pour chaque échec, ajouter les étapes de reproduction et une référence
d’anomalie. Pour les performances, conserver les temps individuels et le
résumé par scénario. Les captures et exports excluent les mots de passe et
les cookies de session.

La recette est acquise lorsque les 40 cas ont réussi selon leurs critères.
Tout écart ou cas bloqué est repris dans le rapport de synthèse avec son impact
sur le parcours utilisateur et son état.
