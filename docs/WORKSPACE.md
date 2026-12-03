# Parcours de travail — un coffre, une enquête

[Accueil](../README.md) · [Architecture](ARCHITECTURE.md) · [Sécurité](../SECURITY.md)

## Règle fonctionnelle

**Un coffre correspond à une seule enquête.** Son identifiant est celui de l'enquête. La création s'effectue uniquement sur l'écran des coffres. Un déverrouillage réussi, suivi de la vérification du montage, ouvre directement le workspace. Il n'existe plus de sélection ni de création d'une enquête à l'intérieur d'un coffre.

| Écran | Contenu et actions | Outils OSINT |
|---|---|---|
| Coffres | Créer un coffre d'enquête, déverrouiller et ouvrir, reprendre une enquête déjà déverrouillée, verrouiller | Non |
| Enquête active | Tableau de bord, navigation latérale, contexte de travail, quitter l'enquête ou verrouiller directement | Oui, pour les modules effectivement implémentés |

```mermaid
flowchart TD
    A["Coffres"] -->|"Déverrouiller et ouvrir"| B["Workspace de l'enquête"]
    A -->|"Reprendre un coffre déverrouillé"| B
    B --> C["Métadonnées"]
    C -->|"Tableau de bord"| B
    B -->|"Quitter l'enquête"| A
    B -->|"Verrouiller le coffre"| A
    A --> D["Verrouillage des coffres encore ouverts"]
```

Quitter l'enquête révoque le contexte immédiatement mais ne démonte pas le coffre. Le verrouillage est une action distincte. Le bouton de verrouillage dans le workspace quitte d'abord le contexte, puis demande le démontage. En cas d'échec, l'utilisateur revient aux coffres et l'état réel du montage est affiché.

## Données

Le répertoire déchiffré du coffre est directement l'espace de stockage de son enquête. Aucun nouveau sous-dossier d'enquête n'est créé automatiquement. Les dossiers issus d'une version antérieure, notamment .iozo-workbench/enquetes, sont laissés intacts ; aucune migration, suppression ou importation implicite. La structure de stockage des futures preuves sera définie séparément.

Les résultats ExifTool sont affichés dans le contexte actif mais ne sont pas encore enregistrés automatiquement dans le coffre. L'export JSON explicite reste disponible.

## Contrôles de contexte

- Un seul contexte actif par processus Workbench local, partagé par les onglets autorisés par mTLS ; ce n'est pas un système multi-utilisateur.
- Le serveur vérifie l'état réel du coffre et l'identité du montage gocryptfs. Les répertoires nécessaires à cette vérification sont ouverts par descripteur, sans suivre les liens symboliques, avec contrôle du propriétaire, du mode et de l'identité du montage.
- L'ouverture initiale utilise le formulaire de déverrouillage protégé par CSRF et origine exacte ; la reprise et la sortie utilisent aussi le jeton de contexte. Chaque entrée, sortie ou perte de montage révoque le jeton précédent.
- L'ancien chemin /coffre redirige vers le niveau autorisé ; une création d'enquête imbriquée est refusée. Une analyse POST non autorisée est refusée. Le jeton d'enquête et le montage sont vérifiés avant et après l'analyse ; un résultat terminé après une sortie est écarté.
- Le navigateur revérifie son contexte, efface les résultats lors de la navigation ou d'une révocation, et exige une validation avant l'export.
- Ces contrôles ne permettent pas d'effacer rétroactivement les données déjà vues ou exportées, ni de révoquer des copies hors du coffre. Le serveur conserve ses permissions utilisateur, et le navigateur conserve ses dossiers d'échange explicitement montés jusqu'à sa fermeture.

## Présentation et démonstration

Palette Catppuccin Mocha, accent Lavender. Le workspace conserve la barre latérale INVESTIGATION / OUTILS, le tableau de bord, Métadonnées et une barre supérieure affichant le nom de l'enquête et l'état du coffre. Les futurs modules sont visibles uniquement dans l'enquête, étiquetés « À venir » et inactifs.

```bash
./dist/Enquetes-x86_64.run --demo
```

Déverrouiller COFFRE_TEMOIN avec la phrase fictive `demo` : le tableau de bord s'affiche directement. Tester Métadonnées, quitter l'enquête, éventuellement la reprendre sans ressaisir de phrase, puis verrouiller. Le mode --demo simule les coffres ; aucun véritable montage n'est réalisé.

Voir [TESTS.md](TESTS.md) pour les validations. La vérification manuelle finale reste à effectuer.
