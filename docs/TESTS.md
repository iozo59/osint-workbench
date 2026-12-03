# Validation initiale — 2026-12-03

[Accueil](../README.md) · [Développement](DEVELOPMENT.md)

Tests exécutés sur Arch Linux, Python 3.14.10, gocryptfs 2.7.0. Les contrôles portent sur les sources importées, et non sur une version installable.

| Contrôle | Résultat |
|---|---|
| Syntaxe des scripts Bash | OK |
| Tests unitaires et HTTP/TLS | 13/13 réussis, aucun ignoré |
| Authentification mTLS et protections Host, Origin, CSRF | OK dans les tests |
| Limite de taille, contenu invalide, routes et échappement HTML | OK dans les tests |
| Création d'un coffre chiffré fictif | OK |
| Montage, écriture et démontage | OK |
| Réouverture et récupération des octets fictifs | OK |
| Verrouillage final et suppression du répertoire jetable | OK |
| Application installée préexistante | Service resté actif, PID inchangé |

Le premier essai CLI a expiré pendant l'ouverture avec capture des sorties par des tubes (PIPE). Le nettoyage a été effectué. La reprise avec redirection vers des fichiers temporaires a réussi ; ce comportement est compatible avec des descripteurs hérités par le démon gocryptfs. Le backend historique redirige déjà les sorties des opérations vers DEVNULL. Aucun correctif du moteur de chiffrement n'a été appliqué.

## Reproduire

```bash
python3 -B -m unittest discover -s tests -v
python3 -B tests/smoke_gocryptfs.py --gocryptfs /chemin/vers/gocryptfs
```

Le test gocryptfs est volontairement séparé des tests unitaires : il nécessite une session non privilégiée, FUSE 3, util-linux, un moteur installé et un XDG_RUNTIME_DIR valide. Il utilise un HOME distinct et des données fictives. Il ne supprime pas le répertoire si un montage de test reste actif.

La compilation du paquet portable, le test graphique dans Firefox, l'audit approfondi du chiffrement, les tests des limites de ressources et l'intégration ExifTool restent à faire. La réussite de ces contrôles ne démontre pas une sécurité générale.
