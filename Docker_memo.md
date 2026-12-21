# Publication d'une image Docker sur GHCR

## 1. Construire l'image

Depuis le répertoire du projet (`odema-agent`) :

```bash
docker build --pull -t odema-agent:0.1.0 .
```

Remplacer `0.1.0` par la nouvelle version.

## 2. Ajouter les tags GHCR

Associer l'image au dépôt GitHub de l'organisation :

```bash
docker tag odema-agent:0.1.0 ghcr.io/geo2france/odema-agent:0.1.0
docker tag odema-agent:0.1.0 ghcr.io/geo2france/odema-agent:latest
```

- `0.1.0` : tag de version, conservé pour identifier cette livraison.
- `latest` : tag mobile, mis à jour à chaque nouvelle publication.

## 3. S'authentifier auprès de GHCR

```bash
docker login ghcr.io -u IDENTIFIANT_GITHUB
```

Utiliser un Personal Access Token GitHub avec les permissions nécessaires (`write:packages`).

## 4. Publier les images

```bash
docker push ghcr.io/geo2france/odema-agent:0.1.0
docker push ghcr.io/geo2france/odema-agent:latest
```

Les deux tags désignent la même image.

## Consulter les versions publiées

[Package Odema Agent sur GitHub Container Registry](https://github.com/geo2france/odema-agent/pkgs/container/odema-agent)

## Pour les prochaines versions

Incrémenter le numéro de version (ex. `0.1.1`), puis reprendre les étapes 1 à 4 en remplaçant `0.1.0` par le nouveau numéro.