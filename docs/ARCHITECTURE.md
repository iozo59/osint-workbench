# Architecture

[Accueil](../README.md) · [Sécurité](../SECURITY.md)

## Organisation

```mermaid
flowchart TD
    B["Navigateur dédié"] -->|"HTTPS loopback + mTLS"| W["Serveur Python"]
    W --> K["Wiki / interface HTML-CSS"]
    W --> C["Module coffres.py"]
    C -->|"CLI / stdin"| L["enquetes (Bash)"]
    L --> G["gocryptfs / FUSE"]
    G --> D["Coffres chiffrés hors dépôt"]
```

| Fichier | Responsabilité |
|---|---|
| src/web/server.py | Routes, rendu HTML, TLS, Host/Origin/CSRF, en-têtes HTTP |
| src/web/coffres.py | Validation et rendu du module Coffres, invocation de la CLI |
| src/enquetes | Création, liste, montage et démontage gocryptfs |
| src/web/wiki.html | Aide utilisateur |
| src/web/style.css | Apparence et responsive |
| packaging/portable/demarrer.py | Certificats temporaires, profil, serveur et navigateur dédié |
| packaging/portable/construire.sh | Construction contrôlée du paquet portable |
| packaging/portable/lanceur.sh | Extraction temporaire et lancement |

Le code historique conserve les noms des modules et chemins d'exécution pour limiter les régressions. Le serveur borne à huit les connexions traitées en parallèle et sérialise les opérations de coffre ; le navigateur et le serveur restent deux frontières de confiance distinctes. La modularisation en composants supplémentaires se fera au moment des nouvelles fonctionnalités, avec des tests.

## Mode démonstration

`src/web/demo.py` fournit un backend de simulation sélectionné uniquement par `--demo`. Il conserve au maximum 20 identifiants fictifs en mémoire et réutilise le rendu du module Coffres. Aucun accès aux fichiers d'investigation ni appel à la CLI. Le lanceur portable sélectionne un HOME temporaire et un profil Firefox distinct. Les routes et protections HTTP restent les mêmes.

## Données

Le code source ne contient aucune donnée d'investigation. Le stockage de la CLI utilise le dossier Investigations du HOME de l'utilisateur courant (mode 0700) et les montages utilisent XDG_RUNTIME_DIR/enquetes. Le mode de développement et les tests utilisent des répertoires jetables distincts. Les clés TLS restent dans un dossier privé hors dépôt, indiqué par ENQUETES_TLS_DIR ; les paramètres locaux ne sont pas des valeurs versionnées.

Le module ExifTool est séparé de la gestion des coffres : metadata.py reçoit un seul fichier, le traite dans Bubblewrap sans réseau et retourne des balises JSON. metadata.html et metadata.js affichent et filtrent les résultats ; l'export est explicite et local. Les résultats ne sont pas associés à un dossier d'enquête. Voir [METADATA.md](METADATA.md).
