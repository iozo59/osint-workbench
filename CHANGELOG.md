# Historique

## 0.1.0-dev — durcissement et construction portable (2026-12-03)

- Connexions concurrentes bornées, opérations de coffres sérialisées et validation HTTP renforcée.
- Vérification autonome de la signature OpenPGP Mozilla et de l'empreinte SHA-512 de la copie d'archive incorporée ; suppression de la dépendance au vérificateur de la session Oz.
- Inclusion de la licence du projet et des notices tierces dans le paquet portable.
- 23 tests automatisés réussis ; construction et mode --check du nouveau paquet réussis.
- Pas de mise en production ni de tag : validation graphique et contrôles de release encore nécessaires.

## 0.1.0-dev — 2026-12-03

- Import contrôlé de l'application Enquêtes : interface locale, gestion de coffres, wiki et scripts portables.
- Identité IOZO Workbench, README, architecture, audit, conventions et politique de sécurité.
- Exclusion des clés TLS, profils, coffres et distributions locales ; nouvelle icône générée sans métadonnées personnelles.
- Adaptation des chemins du constructeur portable ; dépendance de vérification Firefox rendue explicite.
- Ajout des premiers tests unitaires et HTTP/TLS (13 réussis) et d’un test optionnel gocryptfs sur des données jetables ([validation](docs/TESTS.md)).

Aucune distribution 0.1.0 ni intégration ExifTool n'est publiée à ce stade. L'application Enquêtes déjà installée reste distincte.
