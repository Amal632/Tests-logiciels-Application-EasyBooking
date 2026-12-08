# Rapport de synthèse qualité

**EasyBooking · Amal et Sarah · 8 décembre 2026**

## Bilan de la recette

**40 cas réussis sur 40.** Aucun cas échoué ou bloqué lors de la campagne de référence. Les quatre catégories atteignent le critère de recette du plan de test.

| Catégorie | Réussis | Points vérifiés |
| --- | ---: | --- |
| Unitaires | 10/10 | Validation des comptes et des créneaux à heure pile |
| Intégration | 10/10 | Inscription, connexion, catalogue, réservation et historique |
| Sécurité | 10/10 | Accès avec session, séparation des comptes et protection des mots de passe |
| Performance | 10/10 | Temps de réponse de l’API sous les charges prévues |

## Résultats marquants

Deux confirmations simultanées pour le même créneau ont donné une seule réservation en base. L’autre demande a reçu le code 409. L’historique d’un compte est resté inaccessible à un autre compte, et une session expirée a bien été refusée.

Les 630 requêtes mesurées ont renvoyé le statut attendu. Les dix scénarios ont respecté leur seuil. Pour la création de comptes, le p95 était de 1 220 ms sur un seuil de 2 000 ms. Le p95 est le temps sous lequel ou auquel environ 95 % des requêtes ont répondu.

## Périmètre et limites

La version testée est le commit 9d6bc11 de la branche Frontend. Les essais ont été menés sous Windows 10 avec Python 3.13.1 et MongoDB 6.0.23. Les essais navigateur ont été réalisés avec Microsoft Edge. Le plan prévoit Chrome, dont le résultat reste à vérifier.

Les mesures décrivent le comportement sous les charges prévues, sur un seul poste de développement avec MongoDB local. Le filtrage et l’annulation des réservations sont hors périmètre du plan.

## Dossier de remise

- [Branche Frontend et code de l’application](https://github.com/Amal632/Tests-logiciels-Application-EasyBooking/tree/Frontend)
- [Plan de test](plan-de-test.md) et [code des tests automatisés](../tests)
- [Fiche d’exécution](fiche-execution.md) et [preuves XML et JSON](preuves)
