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

## Test de régression dans Firefox

```bash
python3 -B tests/smoke_browser.py --firefox-dir /chemin/vers/bundle-firefox
```

Utiliser un bundle Firefox de confiance et une session Wayland non privilégiée. Le test démarre un navigateur sans fenêtre avec Bubblewrap, un profil temporaire, des certificats jetables et des coffres simulés. Le protocole de test Marionette est activé uniquement dans ce navigateur éphémère, sur un port localhost choisi pour le test ; ne pas l'activer dans un profil réel ni sur un poste partagé non fiable. Le test pilote les formulaires HTML natifs et contrôle leur effet sur le simulateur. Il ne valide pas le chiffrement ni le rendu visuel.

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

Les sources sont dans packaging/portable/. Le constructeur exige Bash, Python, curl, GnuPG avec l'option --assert-signer, GNU tar et les outils de calcul d'empreintes. Placer l'archive Firefox officielle et ses fichiers SHA512SUMS et SHA512SUMS.asc dans un dossier hors dépôt, indiqué par `IOZO_FIREFOX_ARCHIVES`. Le vérificateur `verify_firefox.py` récupère la clé publique Mozilla via HTTPS, exige l'empreinte de signature épinglée et compare le SHA-512 de l'archive copiée dans le répertoire de construction. Il utilise un trousseau temporaire, distinct du trousseau personnel. La version Firefox et l'empreinte gocryptfs restent celles de l'application importée.

La construction télécharge gocryptfs et sa licence depuis l'amont ; elle nécessite une action explicite et un accès réseau. Aucun fichier de la session Oz n'est requis en dehors des archives officielles fournies.

```bash
IOZO_FIREFOX_ARCHIVES=/chemin/vers/archives-firefox bash packaging/portable/construire.sh
(cd dist && sha256sum -c Enquetes-x86_64.run.sha256)
./dist/Enquetes-x86_64.run --check
```

Le nom du paquet reste historique à ce stade. Le dossier dist/ est ignoré. Le mode --check utilise un HOME de test et vérifie aussi le lancement du binaire Firefox avec --version ; il n'ouvre pas de fenêtre graphique. Le lancement sans --check ouvre l'application et utilise les coffres du HOME courant : ne pas le confondre avec un test jetable. Avant toute release, vérifier l'actualité des dépendances, les notices, les limites de sécurité et la reproductibilité.

Référence de l'empreinte Mozilla : [Mozilla Security Blog, 10 août 2026](https://blog.mozilla.org/security/2026/08/10/updated-gpg-key-for-signing-firefox-and-thunderbird-releases/), consulté le 3 décembre 2026.

## Démonstration graphique

```bash
./dist/Enquetes-x86_64.run --demo
```

La démonstration lance le serveur HTTPS avec certificat client dans un profil Firefox temporaire. Elle sélectionne explicitement un backend de simulation, limité à 20 coffres fictifs, avec HOME et XDG_RUNTIME_DIR jetables. Elle ne lance pas la CLI de coffres ni gocryptfs.

Vérifier le bandeau MODE DÉMONSTRATION, déverrouiller COFFRE_TEMOIN avec `demo` et constater l'ouverture directe de l'enquête. Tester les métadonnées, quitter l'enquête, reprendre le coffre déverrouillé, puis quitter et verrouiller. Consulter l'aide et fermer la fenêtre. Voir [WORKSPACE.md](WORKSPACE.md). La simulation ne valide pas le chiffrement ; celui-ci est testé séparément. Ne jamais saisir de vraie phrase de passe dans ce mode.

## Module Métadonnées

Voir [METADATA.md](METADATA.md) pour les dépendances système ExifTool, le pipeline isolé, le test optionnel du paquet et les dossiers d'échange. Le test Firefox inclut la sélection, la recherche, l'affichage littéral et l'export JSON dans un dossier de test.

## Déploiement

Le dépôt de développement est indépendant de l'application installée. Ne pas remplacer le service existant, ses certificats ou son profil par ces sources tant que les tests et la migration n'ont pas été validés.
