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

## Démonstration graphique — 2026-12-03

| Contrôle | Résultat |
|---|---|
| Tests automatisés | 26/26, aucun ignoré |
| Simulation : création, ouverture, fermeture et entrées invalides | OK |
| Simulation : plafond de 20 coffres et nouvel état vierge | OK |
| Simulation : aucun appel à la CLI, vérifié par mock | OK |
| Paquet portable reconstruit et empreintes | OK |
| Mode --check (mTLS et coffre témoin réel jetable) | OK |
| Lancement --demo et fenêtre Firefox dédiée | OK, titre Coffres · IOZO Workbench constaté dans Sway |
| Service installé historique | Actif, PID inchangé |
| Rendu détaillé et interactions manuelles | À confirmer par l'utilisateur |

Firefox a émis un avertissement concernant le bus d'accessibilité D-Bus, non disponible dans le bac à sable. Le titre de la page a ensuite été constaté ; l'accessibilité complète n'a pas été vérifiée. Le mode --demo simule les états des coffres et ne constitue pas un test de chiffrement. Aucun tag ni déploiement.

## Régression des formulaires Firefox — 2026-12-03

Lors de l'essai utilisateur, le formulaire POST /coffres a renvoyé 403. Le test `tests/smoke_browser.py` reproduit le problème dans un vrai Firefox avec profil éphémère : Origin vaut null avec Referrer-Policy no-referrer. Selon le [standard Fetch](https://fetch.spec.whatwg.org/#origin-header) et la [documentation MDN](https://developer.mozilla.org/fr/docs/Web/HTTP/Reference/Headers/Referrer-Policy#effet_sur_len-t%C3%AAte_origin), cette politique affecte les navigations de formulaires HTML. Références consultées le 2026-12-03.

Correctif : Referrer-Policy same-origin. Le contrôle exact de Host et Origin et le jeton CSRF restent obligatoires ; aucune origine nulle, absente ou étrangère n'est acceptée.

| Test après correction | Résultat |
|---|---|
| Tests unitaires / HTTP / simulation | 27/27 |
| Origine null ou absente | 403, aucun appel au backend |
| Firefox : envoi du formulaire natif | Origin locale, accepté |
| Firefox : déverrouillage puis verrouillage du coffre simulé | OK |
| Firefox : création de coffre simulé et consultation Wiki | OK |

Le test navigateur est effectué sans fenêtre avec le bundle local de confiance, des données fictives et des certificats temporaires. Il vérifie les interactions, pas le rendu visuel ; la validation manuelle reste à confirmer. Les protections TLS et CSRF n'ont pas été désactivées.

## Module Métadonnées — 2026-12-03

| Contrôle | Résultat |
|---|---|
| Suite automatisée complète | 37/37, aucun ignoré |
| ExifTool 13.55 : extraction réelle sur PNG synthétique, SHA-256 | OK |
| Groupes, indices de copie, structures JSON, grands entiers | OK |
| Entrées invalides, taille maximale, indisponibilité des outils | Rejet |
| Requêtes HTTP : Origin, CSRF, type, taille et exclusion mutuelle | OK |
| Confinement réel : fichier choisi lisible, non modifiable, fichier témoin non accessible, écriture /tmp refusée, loopback hôte inaccessible | OK |
| Nettoyage après succès et échec | OK |
| Firefox : sélection d'un fichier depuis Imports en lecture seule | OK |
| Firefox : extraction, valeurs HTML affichées littéralement, recherche, effacement | OK |
| Firefox : export JSON confirmé vers Exports jetable | OK |
| Construction, vérification des archives et SHA-256 du paquet | OK |
| Autocontrôle du paquet : mTLS, coffres jetables, Wiki, ExifTool | OK |
| Déploiement sur le service historique, audit exhaustif, export Markdown | Non réalisés |

Le test de confinement utilise exclusivement des fichiers et un service local de test. L'export est testé dans un profil Firefox éphémère avec sauvegarde automatique vers un dossier dédié jetable ; le dialogue graphique natif de choix de destination reste à confirmer manuellement. Aucun fichier d'enquête ni photographie de l'apprenant n'a été utilisé.

Régression navigateur : `python3 -B tests/smoke_browser.py --firefox-dir /chemin/vers/bundle-firefox`. Le test utilise un profil et des certificats distincts ; les répertoires d'échange sont supprimés après le test.

## Workspace par enquête — 2026-12-03

| Contrôle | Résultat |
|---|---|
| Suite automatisée complète | 44/44, aucun ignoré |
| Accès direct aux outils avant entrée et sans enquête | Refus ou redirection vers le niveau autorisé |
| Sorties, verrouillage, réouverture et anciens jetons | OK |
| Résultat d'analyse en cours lors de la sortie | Écarté |
| Séparation des enquêtes par coffre | OK |
| Perte ou changement de montage, échec de verrouillage | Contexte révoqué |
| Répertoire ordinaire ou point de montage symbolique | Écriture refusée |
| Firefox isolé : coffre, création d'enquête, workspace, analyse, filtre, export et sortie | OK |
| Firefox isolé : retour aux coffres, verrouillage et accès direct refusé | OK |
| Paquet portable : création d'enquête dans un vrai coffre gocryptfs jetable, verrouillage/réouverture | OK ; enquête retrouvée |
| Paquet portable : ExifTool, mTLS et révocation après sortie | OK |
| Capture de l'interface Métadonnées avec enquête fictive | Navigation et contexte constatés |
| Validation manuelle par l'utilisateur, migration et release | Non réalisées |

Les anciens tests supposant l'accès direct à Métadonnées ont été adaptés à la nouvelle règle produit. Aucun coffre réel ni photographie réelle n'a été utilisé. L'autocontrôle portable vérifie la persistance dans un environnement jetable, pas une migration des dossiers historiques. La capture de démonstration n'est pas publiée dans Git. Une erreur de connexion interrompue au changement de page a été observée et traitée ; la suite navigateur a réussi après correction.

## Correction du parcours : un coffre = une enquête — 2026-12-03

La version précédente proposait une création d'enquête à l'intérieur d'un coffre. Cette étape a été supprimée selon la clarification de l'utilisateur.

| Contrôle | Résultat |
|---|---|
| Suite automatisée complète | 45/45, aucun ignoré |
| Déverrouillage réussi : redirection directe au workspace | OK |
| Échec de phrase ou de vérification du montage : aucun accès | OK |
| Ancienne route /coffre : redirection ; création imbriquée refusée | OK |
| Sortie : retour aux coffres, reprise sans phrase si déverrouillé | OK |
| Verrouillage et révocation, jetons anciens, résultats tardifs | OK |
| Firefox isolé : parcours direct, analyse et export JSON, sortie et reprise | OK |
| Paquet portable reconstruit : ouverture directe, persistance du fichier fictif après verrouillage et réouverture, ExifTool et révocation | OK |

Les tests précédents restent documentés à titre d'historique, mais leur ancien parcours est remplacé. Aucun coffre réel n'est modifié. La validation manuelle reste à faire.
