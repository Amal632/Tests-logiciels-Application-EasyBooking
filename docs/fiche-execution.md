# Fiche d’exécution des tests EasyBooking

**Résultat : 40 cas réussis sur 40.** Aucun cas bloqué ou échoué sur cette exécution.

## Version et environnement

- Exécution locale du **8 décembre 2026** sur `Frontend`, commit [`9d6bc11`](https://github.com/Amal632/Tests-logiciels-Application-EasyBooking/commit/9d6bc11dbf4002a95689524fc863b5d5a1752c27).
- Microsoft Windows 10 Professionnel, Intel(R) Core(TM) i5-6300U CPU @ 2.40GHz, 7,9 Gio de RAM.
- Python 3.13.1, MongoDB 6.0.23.
- Microsoft Edge 158.0.4370.61 pour les essais navigateur. Le plan prévoit Chrome. Le choix du navigateur est configurable via Playwright.
- MongoDB local avec bases temporaires isolées. Les mesures de performance ont été exécutées séparément des autres suites.

## Commandes

```powershell
$env:EASYBOOKING_BROWSER_CHANNEL = "msedge"
.\.venv\Scripts\python.exe -m pytest -q tests/test_unit.py tests/test_integration.py tests/test_security.py --junitxml easybooking-fonctionnel.xml
$env:EASYBOOKING_PERF_REPORT_DIR = "$env:TEMP\easybooking-performance"
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_performance.py --junitxml easybooking-performance.xml
```

Les données, étapes et résultats attendus détaillés figurent dans le [plan de test](plan-de-test.md).

## Unitaires

| Cas | Données et action | Résultat observé | Statut | Preuve |
| --- | --- | --- | --- | --- |
| U01 | Valider une inscription avec ` Amal@Example.com `. | Adresse normalisée en `amal@example.com`. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U02 | Valider une inscription avec `amal.example.com`. | Erreur de validation sur le champ e-mail. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U03 | Valider le nom d’utilisateur `  Amal  `. | Nom normalisé en `Amal`. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U04 | Valider un nom composé de trois espaces. | Erreur de validation sur le champ nom. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U05 | Valider un mot de passe de 7 caractères. | Mot de passe de 7 caractères refusé. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U06 | Valider un mot de passe de 8 caractères. | Mot de passe de 8 caractères accepté. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U07 | Valider un mot de passe de 129 caractères. | Mot de passe de 129 caractères refusé. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U08 | Convertir un début `2030-07-01T14:00:00+02:00`. | Le créneau a été converti en 12 h 00 UTC. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U09 | Convertir un début à `12:15:00Z`. | Code `422` pour 12 h 15. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| U10 | Convertir un début à `12:00:01Z`. | Code `422` pour 12 h 00 min 01 s. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |

## Intégration

| Cas | Données et action | Résultat observé | Statut | Preuve |
| --- | --- | --- | --- | --- |
| I01 | Appeler `/health` et `/health/db` avec MongoDB connecté. | Deux réponses `200` avec l’état `ok`. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I02 | Depuis Chrome, créer un compte avec un formulaire valide. | Code `201`, confirmation affichée et un compte présent en base. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I03 | Tenter une seconde inscription avec la même adresse en majuscules. | Code `409` et un seul compte en base. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I04 | Se connecter depuis Chrome puis recharger la page. | Profil et historique toujours visibles après rechargement. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I05 | Depuis une session ouverte, charger les chambres de démonstration. | Azur (2), Lilas (4) et Terracotta (6) affichées. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I06 | Vérifier un créneau libre, le confirmer dans l’interface, puis le vérifier à nouveau. | Confirmation affichée, réservation visible dans l’historique puis créneau indiqué comme occupé. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I07 | Confirmer simultanément le même créneau de la même chambre depuis deux comptes. | Codes `201` et `409` et une seule réservation enregistrée. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I08 | Réserver la même chambre à deux heures consécutives. | Les deux créneaux consécutifs ont reçu un code `201`. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I09 | Préparer deux créneaux terminés, un en cours et deux à venir pour le même compte. Charger l’historique. | Deux réservations passées triées par ordre décroissant. Trois réservations en cours ou à venir triées par ordre croissant. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| I10 | Tenter de confirmer un créneau passé, puis un créneau futur pour une chambre inconnue. | Codes `422` puis `404`. Aucune réservation écrite. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |

## Sécurité

| Cas | Données et action | Résultat observé | Statut | Preuve |
| --- | --- | --- | --- | --- |
| S01 | Consulter `GET /rooms` sans cookie. | Code `401` pour le catalogue sans session. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S02 | Envoyer une confirmation valide sans cookie. | Code `401` et aucune réservation écrite. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S03 | Demander `GET /reservations` sans session. | Code `401` et réponse limitée au message d’erreur. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S04 | Créer une réservation avec A puis consulter l’historique avec B. | Réservation visible pour A. Historique vide pour B. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S05 | Comparer les échecs de connexion pour un compte inconnu et un mauvais mot de passe. | Deux réponses `401` identiques. Aucun cookie ni session créée. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S06 | Inspecter la réponse de connexion et le cookie dans un navigateur local. | Cookie `HttpOnly`, `SameSite=Lax`, durée maximale de 2 592 000 secondes. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S07 | Consulter le document MongoDB d’un compte créé via l’API. | Hachage Argon2id vérifiable et mot de passe en clair absent. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S08 | Se déconnecter et rappeler une route protégée avec le jeton de test de la session fermée. | Session supprimée de MongoDB et ancien identifiant refusé avec `401`. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S09 | Préparer une session dont la date d’expiration est passée et tenter d’accéder au profil. | Code `401` alors que le document de session expiré était encore en base. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |
| S10 | Envoyer une inscription invalide avec un mot de passe fictif et une adresse mal formée. | Code `422` sans mot de passe, adresse saisie ni champ de saisie brute. | Réussi | [Rapport XML](preuves/fonctionnel.xml) |

## Performance

Les 630 requêtes mesurées ont renvoyé le statut attendu. Cinq requêtes d’échauffement par scénario sont exclues du p95.

| Cas | Scénario | Succès | p95 mesuré | Seuil p95 | Statut | Preuve |
| --- | --- | ---: | ---: | ---: | --- | --- |
| P01 | `GET /health` | 50/50 | 7,4 ms | 150 ms | Réussi | [Mesures JSON](preuves/performance/P01.json) |
| P02 | `GET /health/db` | 50/50 | 23,9 ms | 350 ms | Réussi | [Mesures JSON](preuves/performance/P02.json) |
| P03 | `GET /rooms` avec 100 chambres | 50/50 | 11,6 ms | 350 ms | Réussi | [Mesures JSON](preuves/performance/P03.json) |
| P04 | `GET /rooms` avec 100 chambres | 100/100 | 69,9 ms | 900 ms | Réussi | [Mesures JSON](preuves/performance/P04.json) |
| P05 | `GET /rooms/{id}/availability` sur des créneaux libres | 50/50 | 13,8 ms | 350 ms | Réussi | [Mesures JSON](preuves/performance/P05.json) |
| P06 | `GET /rooms/{id}/availability` sur des créneaux occupés | 100/100 | 114,2 ms | 900 ms | Réussi | [Mesures JSON](preuves/performance/P06.json) |
| P07 | `GET /reservations` pour un compte ayant 100 réservations | 50/50 | 13,8 ms | 500 ms | Réussi | [Mesures JSON](preuves/performance/P07.json) |
| P08 | `GET /reservations` pour un compte ayant 100 réservations | 100/100 | 139,1 ms | 1200 ms | Réussi | [Mesures JSON](preuves/performance/P08.json) |
| P09 | `POST /register` avec des comptes distincts | 30/30 | 1220,0 ms | 2000 ms | Réussi | [Mesures JSON](preuves/performance/P09.json) |
| P10 | `POST /reservations` sur des créneaux distincts | 50/50 | 80,0 ms | 1200 ms | Réussi | [Mesures JSON](preuves/performance/P10.json) |

Le [rapport pytest de performance](preuves/performance.xml) confirme les 10 résultats P01 à P10.

## Vérification complémentaire dans Chrome

Le 8 décembre 2026, la suite d’intégration a été relancée sur le commit
`feb141e` avec Google Chrome `158.0.8127.37`, Python `3.12.16` et une base
MongoDB temporaire par cas. La suite a réussi **10 cas sur 10**. Quatre
d’entre eux pilotent le navigateur : I02 pour l’inscription, I04 pour la
session après rechargement, I05 pour le catalogue et I06 pour la confirmation
et l’historique. Les six autres vérifient l’intégration par l’API.

PowerShell :

```powershell
$env:EASYBOOKING_BROWSER_CHANNEL = "chrome"
.\.venv\Scripts\python.exe -m pytest -v tests/test_integration.py --junitxml=docs/preuves/integration-chrome.xml
```

[Export XML de la vérification Chrome](preuves/integration-chrome.xml)
