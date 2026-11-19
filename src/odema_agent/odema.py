import re
import pandas as pd
from smolagents.tools import tool
import requests
from odema_agent.banatic import get_epci, search_epci

# --------------------------------------------------
# Outil Odema
# --------------------------------------------------



@tool
def get_household_wastes(
    territory: str, 
    annee: int, 
    details: list[str] = []) -> str:
    """
    Récupère les tonnages de déchets ménagers collectés pour un territoire (EPCI ou Région)
    et une année donnée. Les données indique le type de déchets collecté (lib_dechet) et le mode de traitement vers
    lequel il est orienté (lib_traitement).
    Ne pas appeler plusieurs fois cet outil avec les même arguments, sauf en cas d'erreur réseau.
         
    Gestion des dimensions de restitution :

    - Si l'utilisateur ne demande pas de ventilation par type de déchet,
      ne pas inclure "lib_dechet" dans group_by.

    - Si l'utilisateur ne demande pas de ventilation par type de traitement,
      ne pas inclure "lib_traitement" dans group_by.

    - Si l'utilisateur demande une ventilation par type de déchet
      ET par type de traitement, inclure les deux dimensions dans group_by.

    - Si aucune ventilation n'est demandée, utiliser group_by=[]
      pour obtenir le tonnage global.

    Args:
        territory: Nom du territoire ou code SIREN de l'EPCI (9 chiffres).
        annee: Année de collecte des déchets.
        details: Liste des dimensions à détailler dans les résultats.
            Valeurs possibles :
            - "lib_dechet" : détail par type de déchet.
            - "lib_traitement" : détail par type de traitement.
    """

    if annee < 2017 or (annee <= 2023 and annee % 2 == 0): # année SANS enquête : avant 2017, paire entre 2017 et 2023
        return {"status":"no_data", 
                "message":f"Aucune enquête n'a été menée en {annee}. Il faut l'indiquer à l'utilisateur sans pousser plus loin la réflexion."}

    # TODO : gérer le cas où la réponse porte sur la Région (territory = None | 'Hauts-de-France') : utiliser l'autre dataset et modifier les filtres OGC
    # TODO : expliquer l'erreur en cas de territoire non trouvé
    
    if territory.lower().strip() == 'hauts-de-france' or territory is None :
        resolved_territory = {"name" : "Hauts-de-France", "nature_juridique": 'Région'}
    elif re.fullmatch(r"\d{9}", territory.strip()):
        siren = territory.strip() # Vérifier d'abbord que le SIREN est bon !
        resolved_territory = get_epci(siren)
        # Recherche directe par SIREN
    else:
        search_result = search_epci(nom=territory)
        if search_result.get('status') == "ambiguous" :
            candidates = [   { "name": e["nom"], "siren": e["siren"] } for e in search_result.results ]
            return {"status": "ambiguous", 
                    "message": "Merci de préciser de quel territoire il s'agit.",
                    "candidates": candidates}
        elif search_result.get('status') == "resolved":
            resolved_territory = search_result["results"][0]
        elif search_result.get('status') == "not_found":
            return {"status":"not_found", "message":f"Impossible de trouver l'EPCI {territory}"}
        else :
            return {"status":"error", "message":"Erreur lors de la résolution de l'EPCI."}

    url = "https://www.geo2france.fr/geoserver/odema/ows"

    if resolved_territory.get('nature_juridique') == "Région" :
        ogc_filter = f"""
            <Filter>
                    <PropertyIsEqualTo>
                        <PropertyName>annee</PropertyName>
                        <Literal>{annee}</Literal>
                    </PropertyIsEqualTo>
            </Filter>
        """
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/", "name":
                      "Destination des déchets ménagers dans les Hauts-de-France", "producer": "Odema"}
    else :
        ogc_filter = f"""
            <Filter>
                <And>
                    <PropertyIsEqualTo>
                        <PropertyName>epci_siren</PropertyName>
                        <Literal>{resolved_territory["siren"]}</Literal>
                    </PropertyIsEqualTo>
                    <PropertyIsEqualTo>
                        <PropertyName>annee</PropertyName>
                        <Literal>{annee}</Literal>
                    </PropertyIsEqualTo>
                </And>
            </Filter>"""
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/dataset/c60bd751-b4e3-4eb0-bbf0-d2252d705105", "name":
                             "Destination des déchets ménagers par EPCI", "producer": "Odema"}

    params = {
        "service": "WFS",
        "version": "1.1.0",
        "request": "GetFeature",
        "typename": "odema:destination_dma_region_v2" if resolved_territory.get('nature_juridique') == "Région" else "odema:destination_dma_epci_harmonise",
        "outputformat": "application/json",
        "filter": ogc_filter
    }

    response = requests.get(
        url,
        params=params,
        timeout=30
    )

    response.raise_for_status()
    
    features = response.json().get("features", [])

    records = [
        feature.get("properties", {})
        for feature in features
    ]
    
    if len(records) < 1 :
      return (
        f"Aucune donnée disponible pour l'EPCI {siren} "
        f"en {annee}. Aucune enquête n'a peut-être été réalisée."
    )

    df = pd.DataFrame(records)
    
    if details:
        result = (
            df.groupby(details, dropna=False)
            .agg(tonnage=("tonnage", "sum"))
            .reset_index()
        )
    else:
        result = pd.DataFrame({
            "tonnage": [df["tonnage"].sum()]
        })

    #return df
    return {"territory": resolved_territory,
            "metadata": {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/dataset/c60bd751-b4e3-4eb0-bbf0-d2252d705105", "name":
                             "Destination des déchets ménagers par EPCI", "producer": "Odema"},
            "results":result.to_json(index=False, double_precision=2, orient="records") }