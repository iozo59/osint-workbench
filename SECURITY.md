# Sécurité

[Accueil](README.md) · [Architecture](docs/ARCHITECTURE.md)

## Statut et signalement

Version de développement, sans garantie de sécurité ni support de production. Les contrôles existants ne constituent pas une certification. Signaler les vulnérabilités via le canal privé de signalement de vulnérabilités GitHub si disponible ; sinon demander un canal privé au mainteneur avant de partager des détails. Ne jamais inclure de secret, donnée d'enquête ou fichier privé dans une issue publique.

## Frontières de confiance

- Le serveur écoute uniquement sur 127.0.0.1 ; mTLS obligatoire, TLS 1.2 minimum. Le certificat client n'est pas une isolation du système d'exploitation.
- Le serveur s'exécute avec les permissions de l'utilisateur local. Ne pas lui donner un accès arbitraire au système de fichiers. Le navigateur portable est isolé par Bubblewrap, mais partage le réseau hôte et le socket Wayland.
- Le chiffrement gocryptfs protège les données au repos ; un coffre monté est accessible en clair selon les permissions du système. Verrouiller après utilisation.
- La protection CSRF et la validation Host/Origin sont nécessaires mais ne remplacent pas la réduction de surface d'attaque.
- Le mode portable crée des certificats et un profil temporaires. La clé de confiance et les profils ne doivent jamais être distribués. Le dépôt ne contient aucun certificat opérationnel.
- Les futures analyses de fichiers hostiles nécessitent un processus isolé avec restrictions d'accès, limites de ressources et dépendances à jour. ExifTool n'est pas encore intégré.

Ne pas exposer le serveur à Internet, exécuter en root, utiliser des dossiers d'enquête réels en développement ni désactiver la validation TLS pour contourner une erreur. Les utilisateurs doivent vérifier les versions des dépendances avant usage.
