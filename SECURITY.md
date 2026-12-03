# Sécurité

[Accueil](README.md) · [Architecture](docs/ARCHITECTURE.md)

## Statut et signalement

Version de développement, sans garantie de sécurité ni support de production. Les contrôles existants ne constituent pas une certification. Signaler les vulnérabilités via le canal privé de signalement de vulnérabilités GitHub si disponible ; sinon demander un canal privé au mainteneur avant de partager des détails. Ne jamais inclure de secret, donnée d'enquête ou fichier privé dans une issue publique.

## Frontières de confiance

- Le serveur écoute uniquement sur 127.0.0.1 ; mTLS obligatoire, TLS 1.2 minimum. Le certificat client n'est pas une isolation du système d'exploitation.
- Le serveur s'exécute avec les permissions de l'utilisateur local. Ne pas lui donner un accès arbitraire au système de fichiers. Le navigateur portable est isolé par Bubblewrap, mais partage le réseau hôte et le socket Wayland.
- Le chiffrement gocryptfs protège les données au repos ; un coffre monté est accessible en clair selon les permissions du système. Verrouiller après utilisation.
- La protection CSRF et la validation Host/Origin sont nécessaires mais ne remplacent pas la réduction de surface d'attaque. Les requêtes POST de coffres refusent les en-têtes ambigus, les encodages de transfert et les champs inconnus ; leur corps est limité à 32 000 octets. L'endpoint Métadonnées utilise une entrée binaire distincte de 32 Mio maximum et un jeton CSRF dans un en-tête. La politique de référent est `same-origin` : elle conserve l'origine locale des formulaires HTML mais ne transmet pas le référent vers une autre origine. Une origine nulle, absente ou étrangère reste refusée. La validation CSRF reste obligatoire.
- Le serveur de développement accepte au maximum huit traitements de connexion simultanés (file d'attente TCP demandée : 16) et une opération de coffre à la fois. Il applique un délai d'inactivité de 10 secondes aux sockets. Ces mesures ne garantissent pas une durée maximale absolue de connexion et ne constituent pas une limite mémoire ou CPU au niveau du système.
- Le mode portable crée des certificats et un profil temporaires. La clé de confiance et les profils ne doivent jamais être distribués. Le dépôt ne contient aucun certificat opérationnel.
- Le mode explicite `--demo` utilise uniquement des coffres simulés et volatils, sans appel aux commandes de chiffrement ; ne jamais y saisir de vraies phrases de passe. Le HOME temporaire évite d'utiliser les coffres réels, mais le serveur n'est pas un bac à sable système.
- Un coffre = une enquête. Les outils nécessitent une enquête ouverte, un montage gocryptfs vérifié et un jeton de contexte valide. Les transitions POST utilisent aussi le contrôle d'origine et CSRF. Les résultats d'une analyse terminée après fermeture sont refusés ; les onglets revérifient leur contexte. Le verrouillage invalide le contexte même si le démontage échoue. Les données déjà exportées ne sont pas révoquées. Un seul contexte par processus local ; aucune garantie d'isolation entre clients possédant le même accès mTLS. Voir [WORKSPACE.md](docs/WORKSPACE.md).
- Le module ExifTool s'exécute dans un bac à sable distinct sans réseau, avec une seule entrée fixe en lecture seule, racine remontée en lecture seule et limites prlimit. Les valeurs sont non fiables et affichées comme texte. Les données restent en clair dans un fichier temporaire privé durant l'analyse ; le navigateur et le serveur ne bénéficient pas de toutes les restrictions de l'extracteur. Voir [le guide](docs/METADATA.md) pour les limites et les dossiers d'échange explicites. Aucun stockage automatique ni service externe.

Ne pas exposer le serveur à Internet, exécuter en root, utiliser des dossiers d'enquête réels en développement ni désactiver la validation TLS pour contourner une erreur. Les utilisateurs doivent vérifier les versions des dépendances avant usage.
