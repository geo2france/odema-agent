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
    territory: str | list[str], 
    annee: int | list[int], 
    details: list[str] = []) -> str:
    """
    Récupère les tonnages de déchets ménagers collectés pour un territoire (EPCI ou Région)
    et une année donnée. Les données indique le type de déchets collecté (lib_dechet) et le mode de traitement vers
    lequel il est orienté (lib_traitement).
    Ne pas appeler plusieurs fois cet outil avec les même arguments, sauf en cas d'erreur réseau.
         

    Args:
        territory: Listes des territoires (noms ou code SIREN de 9 chiffres).
        annee: Liste des années de collecte des déchets.
        details: Liste des dimensions à détailler dans les résultats.
            Valeurs possibles :
            - "lib_dechet" : détail par type de déchet.
            - "lib_traitement" : détail par type de traitement.
            - "territory" : détail par territoire
    """

    annee = annee if isinstance(annee, list) else [annee]

    territory = territory if isinstance(territory, list) else [territory]


    if all(a < 2017 or (a <= 2023 and a % 2 == 0) for a in annee):
        return NoData(message=f"Aucune enquête n'a été menée pour les années {annee}.")


    # Cette partie est un peu fragile
    # TODO Construire une fonction search_epci plus robuste, qui supporte des noms, des siren, voir un mixte des deux.

    if not territory or any( str(value).strip().lower() == "hauts-de-france" for value in territory ):
        resolved_territory = [{"name" : "Hauts-de-France", "nature_juridique": 'Région'}]
    elif all(re.fullmatch(r"\d{9}", str(value).strip()) for value in territory):
        sirens = [value.strip() for value in territory]
        # Vérifier d'abord que tous les SIREN sont valides !
        resolved_territory = [get_epci(siren)["results"][0] for siren in sirens]
        # Recherche directe par SIREN
    else:
        resolved_territories = []
        ambiguous_territories = []
        not_found = []

        for territory_name in territory:
            search_result = search_epci(nom=territory_name)

            if search_result.get("status") == "ambiguous":
                candidates = [
                    {"name": e["nom"], "siren": e["siren"]}
                    for e in search_result["results"]
                ]
                ambiguous_territories.append({
                    "territory": territory_name,
                    "candidates": candidates
                })

            elif search_result.get("status") == "resolved":
                resolved_territories.append(search_result["results"][0])

            elif search_result.get("status") == "not_found":
                not_found.append(territory_name)

            else:
                return Error(message="Erreur lors de la résolution des EPCI.")

        if ambiguous_territories:
            return Ambiguous(
                message="Merci de préciser les EPCI correspondant aux territoires ambigus.",
                results=ambiguous_territories
            )

        if not_found:
            return NotFound(
                message=f"Impossible de trouver les EPCI suivants : {', '.join(not_found)}"
            )

        resolved_territory = resolved_territories

    url = "https://www.geo2france.fr/geoserver/odema/ows"

    if resolved_territory[0].get('nature_juridique') == "Région" :
        conditions = [{ "field": "annee", "op":"in", "value": annee}]
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/", "name":
                      "Destination des déchets ménagers dans les Hauts-de-France", "producer": "Odema"}
    else :
        conditions = [{ "field": "annee", "op":"in", "value": annee}, { "field": "epci_siren", "op":"in", "value": [t["siren"] for t in resolved_territory ] }]
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/dataset/c60bd751-b4e3-4eb0-bbf0-d2252d705105", "name":
                             "Destination des déchets ménagers par EPCI", "producer": "Odema"}

    layer = WfsDataTool(url=url, layer="odema:destination_dma_region_v2" if resolved_territory[0].get('nature_juridique') == "Région" 
                        else "odema:destination_dma_epci_harmonise")

    features = layer.get_data(conditions=conditions).get('features')
    
    records = [ #geosjon2json
        feature.get("properties", {})
        for feature in features
    ]
    
    if len(records) < 1 :
      return NoData(message= f"Aucune donnée disponible pour l'EPCI {sirens} " # Attention, ValueError sur siren.
        f"en {annee}. Aucune enquête n'a peut-être été réalisée ou l'EPCI n'a pas répondu.")

    df = pd.DataFrame(records)

    if resolved_territory[0].get('nature_juridique') == "Région" :
        df["territory"] = resolved_territory[0]["name"]
        populations = (
            df.groupby(["annee"], dropna=False)
            ["population"]
            .max()
            .reset_index()
        )
    else :
        df["territory"] = df["epci_nom"] + " (" + df["epci_siren"].astype(str) + ")"
        populations = (
            df.groupby(["annee", "epci_siren"], dropna=False)
            ["population"]
            .max()
            .reset_index()
        )


    print(df)
    print(populations)


# Enrichissement de resolved_territory (ajout des populations)

    for territory in resolved_territory:
        if territory.get('nature_juridique') == "Région" :
            territory["populations"] = (
                populations[
                    ["annee", "population"]
                ]
                .set_index("annee")["population"]
                .to_dict()
            )
        else :
            siren = territory.get("siren")

            if siren:
                territory["populations"] = (
                    populations.loc[
                        populations["epci_siren"].astype(str) == str(siren),
                        ["annee", "population"]
                    ]
                    .set_index("annee")["population"]
                    .to_dict()
                )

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

