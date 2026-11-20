import requests
from smolagents.tools import tool

# Unused
@tool
def search_catalog(query_string: str) -> object:
    """
    Recherche des jeux de données dans le catalogue de métadonnées de l'Odema
    (Observatoire déchets-matières des Hauts-de-France).
    
    Périmètre géographique :
    Le catalogue couvre exclusivement la région Hauts-de-France.
    Il est donc inutile d'ajouter "Hauts-de-France" ou le nom d'un département
    dans la recherche pour préciser le périmètre géographique.
    Ces termes risquent au contraire de multiplier inutilement les résultats.
    
    Ce catalogue ne doit pas être utilisé pour rechercher des territoires.

    La recherche est effectuée sur l'ensemble des champs textuels indexés
    du catalogue (titres, résumés, mots-clés, etc.).

    Args:
        query_string: Expression de recherche textuelle utilisant impérativement la syntaxe
            Elasticsearch.

            La recherche peut être globale (sans préciser de champ) ou utiliser
            des opérateurs booléens pour combiner plusieurs termes.


    Returns:
        object: Liste des jeux de données correspondants, contenant pour
            chaque résultat :
            - name : titre du jeu de données.
            - abstract : résumé descriptif.
            - url : lien vers la fiche de métadonnées.

    Stratégie de recherche :
        Construire une requête unique et suffisamment large dès le premier appel.
        Utiliser la syntaxe Elasticsearch query_string pour combiner les termes
        et leurs synonymes plutôt que d'effectuer plusieurs recherches successives.

        - OR : regrouper les synonymes et variantes d'un même concept.
        - AND : associer plusieurs concepts complémentaires.
        - NOT : exclure un terme lorsque cela est pertinent.
        - Les guillemets permettent de rechercher une expression exacte.
        - Les parenthèses permettent de grouper les conditions.

        Ne surtout pas multiplier les appels pour tester différentes formulations.

        Exemples de requêtes :
            - ISDND OR "installation de stockage de déchets non dangereux"
            - (biodéchets OR "déchets organiques") AND collecte
            - (OMR OR "ordures ménagères résiduelles") AND traitement
            - (recyclage OR valorisation) AND (plastique OR papier)
    """

    url = "https://www.geo2france.fr/geonetwork/odema/api/search/records/_search"

    params = {
        "bucket": "bucket"
    }

    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json;charset=UTF-8"
    }

    payload = {
        "from": 0,
        "size": 100,
        "_source": [
            "resourceTitleObject",
            "resourceAbstractObject"
        ],
        "query": {
            "query_string": {
                #"query": "+resourceType:dataset"
                "query": query_string
            }
        }
    }
    
    response = requests.post(
        url,
        params=params,
        headers=headers,
        json=payload
    )

    response.raise_for_status()

    data = response.json()

    results = list()

    for e in data['hits']['hits']:
        source = e.get("_source")
        results.append({
            "metadata_url": f"https://www.geo2france.fr/geonetwork/odema/datahub/dataset/{e.get('_id')}",
            "name": source.get('resourceTitleObject',{}).get('default'),
            "abstract": source.get('resourceAbstractObject',{}).get('default'),
            "score": e.get("_score"),
        })

    return results