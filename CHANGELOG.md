# Historique

## 0.2.0-dev — ouverture directe (2026-12-03)

- Clarification du produit : un coffre = une enquête. Suppression de la création et sélection imbriquées ; ouverture directe au déverrouillage, reprise depuis les coffres.
- Conservation de la vérification du montage et de la révocation des accès ; aucune migration des données existantes.
- 45 tests réussis et parcours Firefox réussi.

## 0.2.0-dev — workspace par enquête (2026-12-03)

- Séparation Coffres / Enquêtes du coffre / Workspace ; création et persistance des enquêtes dans le montage chiffré, sans migration des dossiers existants.
- Contrôles de contexte côté serveur, jetons révoqués à la sortie et au verrouillage, résultats tardifs refusés.
- Navigation latérale Catppuccin Mocha / Lavender ; outils futurs désactivés et identifiés.
- Parcours de démonstration en mémoire, 44 tests réussis, tests Firefox et autocontrôle portable sur coffre jetable réussis.
- Enregistrement des preuves et des résultats dans les enquêtes, validation manuelle et release encore à faire.

## 0.2.0-dev — module Métadonnées (2026-12-03)

- Extraction ExifTool locale et isolée : un fichier, arguments fixes, limites, SHA-256, groupes et copies, recherche.
- Export JSON avec confirmation et dossiers d’échange optionnels ; import en lecture seule.
- Tests unitaires, HTTP, confinement réel et navigateur Firefox ; aucune utilisation de données d'enquête.
- Version de développement ; export Markdown, audit approfondi, déploiement et release restent à faire.

## 0.1.0-dev — correction des formulaires Firefox (2026-12-03)

- Correction du conflit entre Referrer-Policy no-referrer et le contrôle strict Origin sur les navigations POST ; adoption de same-origin, sans accepter les origines nulles ou étrangères.
- Ajout du test de régression utilisant un vrai Firefox temporaire en mode sans fenêtre. Les formulaires natifs et le Wiki passent ; 27 tests unitaires/HTTP réussis.

## 0.1.0-dev — démonstration graphique (2026-12-03)

- Mode --demo avec coffres fictifs en mémoire, bandeau explicite, limites et profil Firefox éphémère.
- Tests du simulateur sans appel à la CLI ; 26 tests automatisés réussis.
- Paquet reconstruit et autocontrôle réel réussi. Fenêtre Firefox ouverte et titre de la page Coffres vérifié sous Sway ; essai manuel complet restant.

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
