import json
import re
import requests

NATURES_JURIDIQUES = {
    "CU": "Communauté urbaine",
    "CA": "Communauté d'agglomération",
    "CC": "Communauté de communes",
    "METRO": "Métropole",
    "EPT": "Établissement public territorial",
}

api_url = (
    "https://www.banatic.interieur.gouv.fr/"
    "consultation/api/referentiel/groupement"
    )


# TODO : créer une classe Banatic pour interroger l'API. Si besoin, utiliser pydantic
# Remplacer par https://api.collectivites.beta.gouv.fr/referentiel ?

def search_epci(nom: str) -> object:

    params = {
        "libelle": nom,
        "siren": "",
        "codeDepartement": "",
        "naturesJuridiques": "CC;CA;CU;METRO", # On limite aux EPCI à fiscalité propre
        "offset": 0
    }

    try:
        response = requests.get(api_url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

    except requests.RequestException as e:
        return {"status":"error", "message": f"Erreur lors de la connexion à BANATIC : {e}"}

    except ValueError:
        return {"status":"error", "message": "Erreur : réponse JSON invalide de BANATIC."}


    # Extraction de la liste des résultats
    def find_records(obj):
        if isinstance(obj, list):
            return obj

        if isinstance(obj, dict):
            for key in (
                "content", "data", "items",
                "results", "groupements", "resultats"
            ):
                if key in obj:
                    result = find_records(obj[key])
                    if result is not None:
                        return result

        return None

    records = find_records(data)

    if not records:
        return {
            "status": "not_found",
            "message": "Aucun EPCI trouvé."
        }

    results = []

    for item in records:
        if not isinstance(item, dict):
            continue

        # Extraction tolérante aux variantes de noms de champs
        fields = {
            str(k).lower(): v
            for k, v in item.items()
        }

        if fields.get("siren"):
            results.append({
                "nom": fields.get("nom"),
                "siren": str(fields.get("siren")),
                "nature_juridique": NATURES_JURIDIQUES.get( (fields.get("naturejuridique") or "").upper() )
            })

    if not results:
        return {
            "status": "error",
            "message": "Structure de réponse BANATIC non reconnue.",
            "raw_response": data
        }

    if len(results) == 1:
        status = "resolved"
    else:
        status = "ambiguous"

    return {
        "status": status,
        "query": nom,
        "count": len(results),
        "results": results
    }


def get_epci(siren: str) -> dict:
    siren = siren.strip()

    # Validation du SIREN
    if not re.fullmatch(r"\d{9}", siren):
        return {
            "status": "error",
            "data": None,
            "message": "Le SIREN doit contenir exactement 9 chiffres.",
        }

    response = requests.get(
        api_url,
        params={"siren": siren},
        timeout=15
    )
    response.raise_for_status()

    groupements = response.json()["data"]["groupements"]

    if len(groupements) < 1 :
        return {
            "status": "no_found",
            "message": f"Aucun EPCI ne correspond au siren {siren}"
        }
    else :
        return { "status": "resolved",
                "results": [{
                    "nom": groupements[0].get("nom"),
                    "siren": str(groupements[0].get("siren")),
                    "nature_juridique": NATURES_JURIDIQUES.get( (groupements[0].get("naturejuridique") or "").upper() )
                    }]
                }
