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

## Durcissement et reconstruction portable — 2026-12-03

| Contrôle | Résultat |
|---|---|
| Tests unitaires et HTTP/TLS | 23/23, aucun ignoré |
| Saturation simulée des huit places de connexion | Refus puis reprise du service |
| Opération de coffre concurrente | Refus 503 puis reprise |
| Content-Length dupliqué, Transfer-Encoding et champ inattendu | Rejet |
| Analyse du manifeste SHA512 | 5 tests : correspondance, altération, ambiguïté, chemin et version |
| Signature du manifeste Firefox 160.0.1 | Validée ; empreinte primaire Mozilla épinglée |
| SHA-512 de l'archive Firefox incorporée | Conforme |
| SHA-256 de l'archive gocryptfs 2.7.0 | Conforme à l'empreinte épinglée |
| Construction du paquet portable | Réussie (environ 99 Mio) |
| Empreinte SHA-256 du paquet local | Conforme au fichier de contrôle généré |
| Mode --check du paquet | Réussi : mTLS, Wiki, cycle du coffre témoin, Firefox --version |
| Service installé historique | Toujours actif, PID inchangé |
| Interface graphique / utilisabilité | Non testée |
| Audit exhaustif et publication binaire | Non réalisés |

Le premier test de saturation avait échoué car un thread de la requête précédente n'avait pas encore libéré sa place ; l'attente bornée et la libération des places acquises ont corrigé le test. La suite suivante a réussi. Le contrôle de signature utilise une empreinte vérifiée dans la publication Mozilla du 10 août 2026, malgré l'absence de confiance Web of Trust dans le trousseau temporaire. Ces contrôles authentifient les archives selon les clés et empreintes retenues ; ils ne démontrent pas l'absence de vulnérabilité des versions utilisées.
