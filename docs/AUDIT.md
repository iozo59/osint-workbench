# Audit initial — 2026-12-03

[Accueil](../README.md)

Audit statique en lecture seule de l'application locale Enquêtes dans un environnement Linux dédié, avec assistance de ChatGPT. Aucun contenu de coffre ni clé privée n'a été lu. Les observations concernent la configuration inspectée à cette date, pas une certification.

## Constat

- Application HTTPS active sur 127.0.0.1:8447, Python 3.14.10, HTML/CSS, authentification par certificat client.
- CLI Bash et gocryptfs 2.7.0 ; navigateur Firefox dédié dans Bubblewrap.
- Version portable existante Linux x86_64/Wayland, environ 99 Mio ; contrôle SHA-256 local réussi, liste de l'archive examinée sans exécution.
- Syntaxe Python et Bash contrôlée ; manifeste JSON valide.
- Aucun dépôt Git ni suite de tests indépendante avant l'import. Un autocontrôle portable existait.
- Dossier TLS privé (0700), fichiers TLS (0600), présents dans l'arborescence installée : ne jamais les copier.
- Serveur local avec permissions de l'utilisateur, sans durcissement systemd spécifique ni limite mémoire dédiée.
- Construction portable dépendante d'un environnement local et de versions épinglées ; indépendance du constructeur à améliorer.

## Décisions d'import

Liste blanche de fichiers sources, aucune copie récursive de l'arborescence installée. Les données, certificats, profils, archives binaires et le lanceur local lié à une session précise sont exclus. L'interface est renommée IOZO Workbench ; son icône est recréée. Les scripts portables sont importés avec adaptation de la structure. Le vérificateur de signature Firefox historique reste une dépendance externe explicite jusqu'à sa généralisation.

Les tests du dépôt sont distincts du premier audit. La construction d'un paquet neuf, la vérification fonctionnelle via Firefox et l'audit approfondi du chiffrement et des frontières de confiance restent à effectuer avant la release.
