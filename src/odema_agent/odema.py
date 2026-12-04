import re
import pandas as pd
from smolagents.tools import tool
import requests
from odema_agent.banatic import get_epci, search_epci
from odema_agent.tools import Ambiguous, Error, NoData, NotFound, Success, WfsDataTool

# --------------------------------------------------
# Outil Odema
# --------------------------------------------------



@tool
def get_household_wastes(
    territory: str, 
    annee: int | list[int], 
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
        annee: Liste des années de collecte des déchets.
        details: Liste des dimensions à détailler dans les résultats.
            Valeurs possibles :
            - "lib_dechet" : détail par type de déchet.
            - "lib_traitement" : détail par type de traitement.
    """

    annee = annee if isinstance(annee, list) else [annee]

    if all(a < 2017 or (a <= 2023 and a % 2 == 0) for a in annee):
        return NoData(message=f"Aucune enquête n'a été menée pour les années {annee}.")
    
    if territory.lower().strip() == 'hauts-de-france' or territory is None :
        resolved_territory = {"name" : "Hauts-de-France", "nature_juridique": 'Région'}
    elif re.fullmatch(r"\d{9}", territory.strip()):
        siren = territory.strip() # Vérifier d'abbord que le SIREN est bon !
        resolved_territory = get_epci(siren)["results"][0]
        # Recherche directe par SIREN
    else:
        search_result = search_epci(nom=territory)
        if search_result.get('status') == "ambiguous" :
            candidates = [   { "name": e["nom"], "siren": e["siren"] } for e in search_result['results'] ]
            return Ambiguous(message= "Merci de préciser de quel territoire il s'agit.",
                    results=candidates)
        elif search_result.get('status') == "resolved":
            resolved_territory = search_result["results"][0]
        elif search_result.get('status') == "not_found":
            return NotFound(message=f"Impossible de trouver l'EPCI {territory}" )
        else :
            return Error(message="Erreur lors de la résolution de l'EPCI.")

    url = "https://www.geo2france.fr/geoserver/odema/ows"

    if resolved_territory.get('nature_juridique') == "Région" :
        conditions = [{ "field": "annee", "op":"in", "value": annee}]
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/", "name":
                      "Destination des déchets ménagers dans les Hauts-de-France", "producer": "Odema"}
    else :
        conditions = [{ "field": "annee", "op":"in", "value": annee}, { "field": "epci_siren", "op":"=", "value": resolved_territory["siren"] }]
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/dataset/c60bd751-b4e3-4eb0-bbf0-d2252d705105", "name":
                             "Destination des déchets ménagers par EPCI", "producer": "Odema"}

    layer = WfsDataTool(url=url, layer="odema:destination_dma_region_v2" if resolved_territory.get('nature_juridique') == "Région" else "odema:destination_dma_epci_harmonise")

    features = layer.get_data(conditions=conditions).get('features')
    
    records = [ #geosjon2json
        feature.get("properties", {})
        for feature in features
    ]
    
    if len(records) < 1 :
      return NoData(message= f"Aucune donnée disponible pour l'EPCI {siren} " # Attention, ValueError sur siren.
        f"en {annee}. Aucune enquête n'a peut-être été réalisée ou l'EPCI n'a pas répondu.")

    df = pd.DataFrame(records)
    
    if details:
        result = (
            df.groupby(["annee"]+details, dropna=False)
            .agg(tonnage=("tonnage", "sum"))
            .reset_index()
        )
    else:
        result = (
            df.groupby("annee", dropna=False)
            .agg(tonnage=("tonnage", "sum"))
            .reset_index()
        )

    return Success(result= {"territory": resolved_territory,
                            "metadata": metadata,
                            "data":result.to_json(index=False, double_precision=2, orient="records")} )

