<div align="center">

<img src="assets/banner.svg" alt="IOZO Workbench — local-first OSINT investigation workspace" width="100%">

**RESEARCH · VERIFY · ANALYZE · DOCUMENT**

[Feuille de route](ROADMAP.md) · [Architecture](docs/ARCHITECTURE.md) · [Développement](docs/DEVELOPMENT.md) · [Sécurité](SECURITY.md) · [Conventions](CONVENTIONS.md) · [Historique](CHANGELOG.md)

`V0.2.0-dev` · `LINUX` · `LOCAL-FIRST` · `GPL-3.0-only`

</div>

## 01 / Mission

IOZO Workbench est un environnement modulaire d'investigation numérique et de renseignement en sources ouvertes. Il est développé en parallèle du [cursus OSINT IOZO](https://github.com/iozo59/osint-curriculum) : les techniques sont étudiées manuellement avant leur intégration dans le logiciel.

*IOZO Workbench is a modular, local-first OSINT investigation workspace. The project grows alongside an independent OSINT curriculum, with a focus on evidence, reproducibility and privacy.*

Le projet n'est ni un service d'investigation en ligne, ni une plateforme de surveillance. Il n'exige pas de service d'IA ou d'API distante.

## 02 / État du projet

Le code initial reprend l'application locale Enquêtes, avec une séparation entre les sources publiables et l'environnement d'exécution privé. Le nom interne de plusieurs composants reste `enquetes` pour préserver leur comportement.

| Fonction | État |
|---|---|
| Interface web locale et wiki | Code importé |
| Coffres chiffrés avec gocryptfs | Code importé |
| Un coffre = une enquête | Ouverture directe du workspace, sortie, reprise et verrouillage |
| HTTPS avec authentification par certificat client (mTLS) | Code importé |
| Navigateur dédié via Bubblewrap (version portable) | Code importé |
| Construction de la distribution portable | Paquet reconstruit, autocontrôle réussi ; release non publiée |
| Analyse locale des métadonnées (ExifTool) | Implémentée en développement : recherche, groupes, SHA-256, JSON |
| Gestion des sources, preuves et chronologie | Prévue |

**Version de développement :** ce dépôt n'est pas encore une distribution prête à l'emploi ni un produit audité pour les investigations sensibles. Voir les [limites de sécurité](SECURITY.md) et le [bilan initial](docs/AUDIT.md).

## 03 / Premiers pas

Linux, Python 3.9+ (voir les versions effectivement testées), Bash et OpenSSL. Les tests TLS utilisent aussi NSS (`certutil`, `pk12util`). Les coffres nécessitent gocryptfs, FUSE 3 et util-linux ; le mode portable nécessite Bubblewrap et une session Wayland. Aucun paquet Python externe n'est requis pour le code importé.

```bash
git clone https://github.com/iozo59/osint-workbench.git
cd osint-workbench
python3 -B -m unittest discover -s tests -v
```

**Validation de développement :** 45 tests automatisés réussis, parcours complet coffre/enquête dans Firefox et autocontrôle du paquet portable sur coffre jetable réussis ([bilan détaillé](docs/TESTS.md)). Le test inclut la persistance chiffrée, ExifTool et la révocation d'accès. La validation manuelle par l'utilisateur reste à confirmer.

Les tests unitaires et HTTP/TLS utilisent des données fictives et des certificats temporaires. Ils n'utilisent ni un profil personnel ni des coffres existants. Pour démarrer une instance de développement, tester le chiffrement ou préparer le paquet, lire [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

### Démonstration graphique

Après construction du paquet (voir [Développement](docs/DEVELOPMENT.md)) :

```bash
./dist/Enquetes-x86_64.run --demo
```

Le mode démonstration utilise un profil Firefox éphémère, un HOME de test et des coffres simulés en mémoire. Utiliser uniquement la phrase de passe fictive `demo`. Aucun chiffrement, montage ou stockage de données d'enquête n'est effectué par le simulateur. Fermer la fenêtre pour terminer. Ne pas confondre ce mode avec le lancement normal ni avec le contrôle gocryptfs réel `--check`.

### Parcours de travail

**Un coffre = une enquête.** Le déverrouillage ouvre directement le workspace. Les outils ne sont accessibles que dans l'enquête active. Quitter l'enquête ramène directement aux coffres ; reprendre un coffre déverrouillé ou le verrouiller sont des actions distinctes. Voir la [spécification fonctionnelle](docs/WORKSPACE.md).

### Analyse des métadonnées

Le module Métadonnées utilise ExifTool installé localement, dans un bac à sable sans réseau, avec des entrées en lecture seule et des limites de ressources. Il est disponible uniquement dans une enquête ouverte, y compris en démonstration : les coffres d'enquête restent simulés mais l'analyse est réelle. Voir [le guide d'utilisation](docs/METADATA.md) pour le fichier d'exemple et les dossiers d'échange facultatifs.

## 04 / Organisation

| Espace | Contenu |
|---|---|
| [src/](src/) | Application web et CLI de coffres |
| [packaging/portable/](packaging/portable/) | Construction et lancement portable |
| [tests/](tests/) | Tests reproductibles avec données fictives |
| [docs/](docs/) | Architecture, audit initial et développement |
| [assets/](assets/) | Identité visuelle du projet |
| [ROADMAP.md](ROADMAP.md) | Objectifs et étapes |
| [SECURITY.md](SECURITY.md) | Frontières de confiance et signalement |
| [CONVENTIONS.md](CONVENTIONS.md) | Règles de contribution |

## 05 / Droit et éthique

Usage autorisé, proportionné et documenté ; respect de la vie privée et de la législation applicable. Le cursus associé enseigne le droit français et le droit de l'Union européenne, notamment le RGPD. Le logiciel peut être étudié dans d'autres pays, mais ses exemples et recommandations juridiques ne constituent pas une autorisation d'agir ni un avis juridique.

Les données réelles d'investigation, clés privées, profils et coffres restent hors du dépôt. Les métadonnées et les résultats d'analyse ne doivent pas être considérés comme des preuves authentifiées sans recoupement.

## 06 / Licence

Le code et les contenus originaux de ce dépôt sont placés sous [GNU GPL version 3](LICENSE) (SPDX : GPL-3.0-only), dans la mesure des droits détenus par leurs auteurs. Les composants tiers restent soumis à leurs propres licences ; voir [THIRD_PARTY.md](THIRD_PARTY.md). Le cursus OSINT conserve sa licence distincte.

---

<div align="center">

**[IOZO](https://github.com/iozo59) / Independent OSINT Learning Portfolio**

*Knowledge is earned through practice.*

</div>
