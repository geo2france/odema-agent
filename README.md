# Agent conversationnel – Odema Hauts-de-France

## Présentation

Agent conversationnel spécialisé dans l'exploitation des données déchets de l'Odema Hauts-de-France.

Il permet aux utilisateurs d'interroger les données en langage naturel, d'effectuer des filtrages et des agrégations, et d'obtenir des réponses synthétiques et compréhensibles.

Le projet repose sur :
- **Smolagents** : orchestration de l'agent et des outils.
- **LLM** : compréhension des questions et formulation des réponses.
- **Python** : outils métiers et traitements des données.
- **Catalogue Odema** : accès aux données (WFS).
- **API Banatic** : obtenir le siren des EPCI pour garantir une interrogation fiable de la base de données de l'Odema.


L'agent fournis par défaut une réponse qui met en avant le résultat principal, mais peut aussi fournir une structure 
différente selon les demandes utilisateurs (CSV, liste à puce, etc..).
Le modèle peut aussi apporter un premier niveau d'analyse à partir des données disponibles.

## Lancement

Pour utiliser l'interface de démonstration : ```uv run src/odema_agent/ui.py```

## Image Docker

À chaque publication d'une release GitHub, l'image est construite et publiée dans
GitHub Container Registry sous `ghcr.io/geo2france/odema-agent`, avec le tag de la
release. Le tag `latest` est également mis à jour pour les releases stables.

```sh
docker pull ghcr.io/geo2france/odema-agent:<tag-de-la-release>
```

Le workflow utilise le `GITHUB_TOKEN` et ne nécessite pas de secret supplémentaire.
La visibilité du package GHCR se règle dans les paramètres du package.

## Exemple de questions

- Quelle est la quantité déchets collectés à Lille en 2024 ?
- Quelle est la quantité de carton collectée par Amiens métropole en 2021 ?
- Donne moi un CSV qui montre les déchets collecté la CC de la Baie de Somme en 2024 ?
- Rédige un petit paragraphe qui présente les déchets collectés à Amiens métropole, notamment au regarde de ce qui se fait en région.
Tu comparera les proportions relatives des différents type de déchets et les modes de traitement utilisés.


## Points de vigilance métier

### Enquêtes

L'agent informe l'utilisateur lorsque la données n'est pas disponible faute d'enquête.

### Territoires

L'agent reformule toujours le territoire demandé par l'utilisateur pour bien préciser le périmètre géopgraphique.

Par exemple si l'utilisateur demande `Arras`, l'agent reformulera `Communauté Urbaine d'Arras` dans sa réponse.

Le territoire est résolu via l'API Banatic


### Nomenclature des déchets

Les données utilisent une nomenclature organisée en catégories et sous-catégories (exemple : `Recyclables > Bois`).

Là encore, si le type de déchet indiqué par l'utilisateur ne correspont pas exactement à celui présent dans la base de données, l'agent le précise.
L'agent est capable de réaliser des aggrégations simple pour mieux répondre a l'utilisateur (exemple : aggréger les types de déchets recyclables).



## Principes de fiabilité

- Les réponses doivent préciser l'année, le territoire, l'indicateur et son unité.
- Ne jamais présenter une donnée comme plus précise ou exhaustive que ne le permettent les sources.
- Le LLM ne doit jamais donner un chiffre qui n'est pas présent dans la base de données. Seul la somme de plusieurs catégorie de déchet est autorisé.

## Évolutions 

Actuellement, le projet ne permet que d'avoir des quantités de déchets par EPCI et par année.

La prochaine évolution permettra d'intégrer la notion de type de traitement (enfouissement, valorisation, etc..)

- Ajout du dataset Region (pour éviter que l'agent ne fasse des aggrégations sur les EPCI)
- Ajout d'un outil et d'instruction permettant à l'agent de données des évolutions entre les années

**Objectif :** faciliter l'accès aux données de l'Odema tout en garantissant la fiabilité la source et la transparence de la source.
