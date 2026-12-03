# Composants tiers

Le dépôt contient les sources propres au projet, et non les binaires des dépendances. Les composants ci-dessous sont utilisés séparément, et ne sont pas relicenciés par IOZO.

| Composant | Projet amont | Licence / informations |
|---|---|---|
| Python | https://www.python.org/ | PSF et notices de la distribution |
| gocryptfs | https://github.com/rfjakob/gocryptfs | MIT ; voir le fichier LICENSE de la version utilisée |
| Firefox | https://www.mozilla.org/firefox/ | MPL 2.0 et autres notices ; voir about:license |
| Bubblewrap | https://github.com/containers/bubblewrap | Voir la licence et les notices de la version installée |
| OpenSSL, NSS, FUSE 3, util-linux | Projets amont / paquets système | Licences respectives |
| ExifTool | https://exiftool.org/ | Dépendance système facultative ; voir la licence amont de la version installée ; non embarqué |

Le script portable hérité utilise Firefox 160.0.1 et gocryptfs 2.7.0. Ces versions correspondent à l'existant importé ; ce ne sont pas des recommandations de versions actuelles. Toute distribution binaire devra vérifier les versions, les signatures, les licences, les obligations de redistribution et les notices avant publication. Les fichiers .run locaux ne sont pas inclus. Le constructeur incorpore LICENSE et THIRD_PARTY.md dans le paquet ainsi que la notice de licence gocryptfs ; vérifier les obligations et les notices Firefox avant toute distribution binaire.
