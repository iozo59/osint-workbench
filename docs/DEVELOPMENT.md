# Développement

[Accueil](../README.md) · [Sécurité](../SECURITY.md)

## Dépendances

Linux et Bash, Python 3.9+ (version locale d'import : 3.14.10), OpenSSL, NSS (certutil, pk12util). Le module Coffres utilise gocryptfs, FUSE 3, util-linux et les permissions Unix. Le navigateur portable utilise Bubblewrap, Wayland et les bibliothèques nécessaires à Firefox. Ne pas installer ni mettre à jour de paquets implicitement depuis ce dépôt.

## Tests

```bash
python3 -B -m unittest discover -s tests -v
bash -n src/enquetes
bash -n packaging/portable/construire.sh
bash -n packaging/portable/lanceur.sh
```

Les tests HTTP créent une autorité de test et un certificat client éphémères dans un dossier temporaire. Ils simulent les opérations des coffres pour ne pas monter de vrai coffre. Aucun test ne doit accéder aux coffres existants de l'utilisateur. Ils vérifient la protection mTLS, les validations HTTP et le rendu ; ils ne constituent pas un audit complet.

## Test optionnel de chiffrement

```bash
python3 -B tests/smoke_gocryptfs.py --gocryptfs /chemin/vers/gocryptfs
```

Ce test utilise un HOME et un répertoire de montage temporaires, exclusivement des données fictives. Il ne doit pas être exécuté en root. Voir le [bilan initial](TESTS.md).

## Instance de développement

Le serveur peut être lancé avec un port distinct et un dossier TLS privé préalablement provisionné (serveur.crt, serveur.key, clients-ca.crt) contenant uniquement des certificats de développement. Importer le certificat client correspondant dans un profil Firefox de test distinct et lui faire reconnaître l'autorité du serveur.

```bash
# Exemples : remplacer les chemins par un environnement de test existant.
HOME=/chemin/prive/home-test \
XDG_RUNTIME_DIR=/chemin/prive/runtime-test \
ENQUETES_TLS_DIR=/chemin/prive/tls-test \
ENQUETES_PORT=8448 \
ENQUETES_GOCRYPTFS=/chemin/vers/gocryptfs \
python3 -B src/web/server.py
```

Avant ce lancement, créer les deux répertoires de test privés distincts (0700) ainsi que le dossier Investigations (0700) dans le HOME de test. Vérifier leurs chemins et permissions. Ne jamais lancer cette instance avec les clés ou coffres de production. Ne pas utiliser `curl -k` ou désactiver la vérification des certificats.

## Version portable

Les sources historiques sont dans packaging/portable/. Le constructeur exige une archive Firefox officielle et ses fichiers SHA512SUMS et SHA512SUMS.asc, ainsi qu'un vérificateur compatible avec le helper historique (fonction verify_archive) ; aucun de ces fichiers ni helper local n'est embarqué. Indiquer leurs chemins hors dépôt via `IOZO_FIREFOX_ARCHIVES` et `IOZO_FIREFOX_VERIFIER`. La version de Firefox et l'empreinte gocryptfs restent celles de l'application importée.

La construction télécharge gocryptfs et sa licence depuis l'amont ; elle nécessite une action explicite et un accès réseau. Avant toute release, remplacer cette dépendance locale par une procédure autonome de vérification des signatures, vérifier les versions, les notices et la reproductibilité, construire l'archive et exécuter son mode --check avec des données jetables. Le dossier dist/ est ignoré.

## Déploiement

Le dépôt de développement est indépendant de l'application installée. Ne pas remplacer le service existant, ses certificats ou son profil par ces sources tant que les tests et la migration n'ont pas été validés.
