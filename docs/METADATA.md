# Module Métadonnées — ExifTool

[Accueil](../README.md) · [Sécurité](../SECURITY.md) · [Développement](DEVELOPMENT.md)

## Utilisation

Déverrouiller un coffre pour ouvrir directement son enquête, ou reprendre un coffre déjà déverrouillé. Le module Métadonnées n'est disponible qu'à ce niveau ([parcours de travail](WORKSPACE.md)). Le module extrait localement les métadonnées du fichier choisi. Le bouton « Analyser un exemple » utilise une image synthétique incluse dans l'application. Pour un fichier personnel, utiliser le sélecteur natif puis « Analyser ». L'affichage conserve les groupes et les indices de copie, fournit la recherche et le filtrage, l'empreinte SHA-256 des octets reçus et un export JSON après confirmation explicite. Le fichier d'origine n'est pas modifié.

Les résultats peuvent contenir des coordonnées, des identifiants, des noms et des dates. Le JSON exporte toutes les balises, indépendamment du filtre d'affichage. Ne jamais le publier sans vérification et minimisation. L'export Markdown et les mécanismes de rédaction sélective restent à développer.

## Dépendances

ExifTool installé par le gestionnaire de paquets, Bubblewrap et prlimit (util-linux). Par exemple sous Arch Linux, le paquet ExifTool est `perl-image-exiftool`. La version locale utilisée pour les tests est 13.55 ; vérifier l'actualité des dépendances avant release. ExifTool n'est pas inclus dans le binaire portable et son absence n'empêche pas d'utiliser les coffres. L'extracteur échoue si ses outils ou son isolation sont indisponibles.

## Navigateur portable

Par défaut, le navigateur dédié ne voit que son HOME éphémère. Pour accéder à des fichiers choisis, préparer deux répertoires privés (mode 0700) distincts, hors du dépôt et des coffres. Ne pas exposer un HOME complet, des archives d'enquête ou un profil Firefox.

```bash
install -d -m 700 "$HOME/Documents/OSINT/Imports" "$HOME/Documents/OSINT/Exports"
IOZO_IMPORT_DIR="$HOME/Documents/OSINT/Imports" \
IOZO_EXPORT_DIR="$HOME/Documents/OSINT/Exports" \
./dist/Enquetes-x86_64.run --demo
```

Placer uniquement une copie autorisée dans Imports. Dans le sélecteur Firefox, ouvrir /home/enquetes/Imports. Pour conserver un export, choisir /home/enquetes/Exports dans le dialogue d'enregistrement. Imports est monté en lecture seule ; Exports est accessible en écriture au navigateur pendant ce lancement. Sans ces variables, aucun dossier d'échange externe n'est monté et les téléchargements restent dans le HOME temporaire. Le mode --demo simule les coffres mais réalise de véritables analyses de fichiers. Le mode --check ignore les dossiers d'échange.

## Pipeline et limites

- POST HTTPS local avec mTLS, contrôle exact de Host/Origin, jeton CSRF et jeton du contexte d'enquête ; contenu binaire brut, sans chemin ou nom fourni à ExifTool. Le montage et le contexte sont revérifiés avant de transmettre les résultats ; sortie de l'enquête ou verrouillage révoquent l'ancien accès.
- Un seul traitement de métadonnées à la fois, entrée de 32 Mio, délai de réception cible 30 s, inactivité 10 s. Le fichier reçu est placé temporairement dans un sous-dossier privé de XDG_RUNTIME_DIR, en clair pendant l'analyse ; suppression en fin de traitement normale. Ce n'est pas un effacement sécurisé ni une garantie de non-écriture dans le swap ou de nettoyage après arrêt brutal.
- ExifTool reçoit le chemin fixe /input/file, monté en lecture seule. Bubblewrap isole ses espaces de noms, dont le réseau ; le système de fichiers racine est remonté en lecture seule, sans montage du home, des coffres ou du bus de session. Les répertoires système requis sont lisibles ; le processus n'est pas une VM. prlimit limite l'espace d'adressage à 512 Mio, le temps CPU à 8 s, les fichiers de sortie à 4 Mio, les descripteurs à 64 et désactive les core dumps ; délai d'exécution de 12 s. Ces limites ne sont pas un plafond mémoire global du serveur ou de tous les processus.
- Commande fixe : `exiftool -config '' -j -G1:4 -a -s -struct -x System:all -- /input/file`. La configuration personnelle est ignorée ; les familles 1 et 4 distinguent le groupe technique et les copies. Le fichier ne peut pas fournir d'options de commande.
- Le serveur rejette les sorties excessives ou invalides (4 Mio de sortie brute, 3 000 balises maximum), retire SourceFile et System, transmet les données en JSON. Le navigateur crée les cellules avec textContent : les valeurs ne sont pas interprétées comme du HTML.
- Les métadonnées du fichier temporaire ne sont pas celles du fichier original. Les entiers hors de la plage exacte JavaScript sont transmis comme chaînes pour éviter un arrondi supplémentaire. Les valeurs sont déclaratives, certaines calculées (Composite) ou converties par ExifTool ; une concordance n'établit pas l'indépendance des sources. L'empreinte ne prouve que les octets reçus, pas l'origine du fichier.
- Aucun stockage automatique dans les coffres, ni envoi externe par le module. Le navigateur portable conserve son réseau partagé et le backend reste un processus utilisateur ; ne pas assimiler cette isolation de l'extracteur à un audit complet du logiciel.

## Documentation amont

[ExifTool application documentation](https://exiftool.org/exiftool_pod.html) : options de lecture JSON, groupes, structures et configuration ; [avertissements de sécurité ExifTool](https://exiftool.org/#security). Consultées le 2026-12-03. Les tests utilisent des images générées et non des données d'enquête.

Voir les résultats dans [TESTS.md](TESTS.md).
