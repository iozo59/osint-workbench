# Feuille de route

[Accueil](README.md)

Les versions ci-dessous sont des objectifs et non des annonces de disponibilité.

| Version | Objectif | État |
|---|---|---|
| 0.1.0 | Reprise de l'application Enquêtes, dépôt propre, tests, documentation | En développement |
| 0.2.0 | Métadonnées ExifTool : analyse locale isolée, lecture seule, filtres, export maîtrisé | Implémentation de développement ; release non publiée |
| 0.3.0 | Recherche inversée d'images : actions explicites, services tiers identifiés | Prévue |
| 0.4.0 | Référentiel juridique FR/UE et liens officiels | Prévue |
| 0.5.0 | Sources, preuves, empreintes et provenance | Prévue |
| 0.6.0 | Matrice de vérification des affirmations | Prévue |
| 0.7.0 | Journal d'investigation et décisions | Prévue |
| 0.8.0 | Reconnaissance DNS passive | Prévue |
| 0.9.0 | Cartographie et chronologie | Prévue |
| 1.0.0 | Environnement intégré et tests de release | Objectif |

## Conditions avant 0.1.0

- [x] Audit initial en lecture seule.
- [x] Import des sources selon liste blanche et exclusion des secrets.
- [x] Documentation de développement et de sécurité.
- [x] Suite initiale de tests automatisés ajoutée.
- [x] Valider les tests dans un environnement jetable et consigner les résultats ([bilan](docs/TESTS.md)).
- [x] Revoir les frontières de confiance et limiter les connexions et opérations simultanées ; limites résiduelles documentées.
- [ ] Valider le durcissement du service installé lors d'une migration séparée ; l'isolation du serveur et les plafonds de ressources du système restent à approfondir.
- [x] Construire une distribution portable et exécuter son autocontrôle avec vérification cryptographique des archives.
- [x] Ajouter un mode graphique de démonstration sans données réelles ; démarrage de la fenêtre Firefox vérifié.
- [ ] Vérifier les versions des dépendances avant release et terminer le test manuel de l'interface Firefox.
- [ ] Vérifier la licence et les fichiers à publier ; créer un tag seulement après validation.

## Conditions avant 0.2.0

L'extracteur ne doit recevoir que le fichier explicitement choisi, en lecture seule, sans accès réseau ni accès aux dossiers d'enquête. Limiter la taille du fichier, la durée, la mémoire et le volume des résultats. Utiliser une version maintenue d'ExifTool, des arguments fixes sans shell et des fixtures générées. Préserver les groupes et doublons de balises, rendre les valeurs non fiables comme texte, afficher les limites et demander confirmation avant export de données sensibles. Aucun téléversement externe implicite.

- [x] Un coffre = une enquête ; ouverture directe du workspace, reprise et révocation des accès à la sortie.
- [x] Extraction isolée, groupes, recherche et SHA-256.
- [x] Export JSON après confirmation, dossiers d'échange explicites.
- [x] Tests du module, du confinement et de Firefox ; autocontrôle du paquet.
- [ ] Valider le dialogue d'enregistrement et le rendu manuels.
- [ ] Export Markdown et export sélectif avec minimisation.
- [ ] Audit approfondi et release, après validation des conditions restantes de 0.1.0.
