# Conventions de développement

[Accueil](README.md) · [Sécurité](SECURITY.md)

- Développement progressif, module par module. Un outil est étudié dans le cursus avant son intégration.
- Règle produit : un coffre = une enquête. Son déverrouillage ouvre directement le workspace ; les outils OSINT ne sont accessibles que dans ce contexte actif. La protection est côté serveur et les tests couvrent les accès directs, les sorties et les jetons périmés. Voir [WORKSPACE.md](docs/WORKSPACE.md).
- Noms de fichiers et identifiants stables ; commentaires utiles, fonctions courtes, dépendances explicites. Le code historique peut rester en français ; éviter les renommages massifs sans tests.
- Privilégier la bibliothèque standard, des interfaces explicites et une consommation de ressources limitée. Aucun accès réseau implicite pour les analyses locales.
- Séparer code, configuration d'exécution, secrets et données. Ne jamais copier le home, les coffres ou le profil du navigateur dans le dépôt. Utiliser uniquement des fixtures synthétiques ou publiques explicitement autorisées et sans données personnelles.
- Préserver les originaux : extraction et calculs en lecture seule ; préciser les limites et distinguer observation, hypothèse et conclusion.
- Aucun changement sur l'application installée sans étape de déploiement distincte et validée.
- Tester les cas attendus et les erreurs, les limites, l'isolation, les contrôles d'accès, l'échappement HTML et la confidentialité ; noter les tests non réalisés.
- Tenir à jour README, ROADMAP, CHANGELOG, documentation et licences tierces. Déclarer explicitement l'assistance IA ; ne pas présenter un test non effectué comme réussi.
- Utiliser des messages Conventional Commits en anglais (feat, fix, docs, test, refactor, build). Examiner le diff et l'inventaire des fichiers avant commit et push. Ne pas créer de tag de release sans validation.

## Checklist avant publication

1. Vérifier `git status --short`, la liste des fichiers indexés et `git diff --cached --check`.
2. Examiner tout nouveau fichier ; chercher clés privées, identifiants, adresses personnelles, bases, archives et données d'investigation. Un .gitignore n'est pas une garantie.
3. Exécuter les tests avec des données synthétiques ; documenter les résultats et les limites.
4. Mettre à jour le journal de développement et les références du cursus si le travail correspond à une activité pédagogique.
