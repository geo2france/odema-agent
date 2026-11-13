
import os
import json
import requests

from dotenv import load_dotenv
from smolagents import ToolCallingAgent, OpenAIModel, tool
import pandas as pd


load_dotenv()

API_KEY = os.environ["OVH_API_KEY"]

# --------------------------------------------------
# Configuration du modèle
# --------------------------------------------------

model = OpenAIModel(
    model_id="gpt-oss-20b",
    api_base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    api_key=API_KEY,

    # Maximum 2 appels au LLM par minute
    requests_per_minute=5,

    temperature=0.2,

)

NATURES_JURIDIQUES = {
    "CU": "Communauté urbaine",
    "CA": "Communauté d'agglomération",
    "CC": "Communauté de communes",
    "METRO": "Métropole",
    "EPT": "Établissement public territorial",
}


@tool
def resolve_epci(nom: str) -> str:
    """
    Résout le nom d'un EPCI à fiscalité propre en identifiant SIREN à partir du référentiel BANATIC.

    À utiliser lorsqu'un utilisateur mentionne un EPCI par son nom
    et qu'il faut obtenir son SIREN pour interroger d'autres outils.

    Si plusieurs correspondances existent, retourner les candidats
    sans choisir arbitrairement.

    Args:
        nom: Nom ou partie du nom de l'EPCI recherché.
             Exemple : "Amiens Métropole".

    Returns:
        Un dictionnaire contenant :
        - status: "success", "ambiguous" ou "not_found"
        - results: liste des EPCI correspondants.

    Important:
        - Si status vaut "resolved", utilise le résultat.
        - Si status vaut "ambiguous", choisi le territoire situé en Hauts-de-France.
        - Ne rappelle pas cet outil avec exactement la même
          requête lorsqu'il retourne "ambiguous".
        - Si status vaut "not_found", informe l'utilisateur.
    """

    url = (
        "https://www.banatic.interieur.gouv.fr/"
        "consultation/api/referentiel/groupement"
    )

    params = {
        "libelle": nom,
        "siren": "",
        "codeDepartement": "",
        "naturesJuridiques": "CC;CA;CU;METRO", # On limite aux EPCI à fiscalité propre
        "offset": 0
    }

    try:
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()

    except requests.RequestException as e:
        return f"Erreur lors de la connexion à BANATIC : {e}"

    except ValueError:
        return "Erreur : réponse JSON invalide de BANATIC."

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
        return json.dumps({
            "status": "not_found",
            "message": "Aucun EPCI trouvé."
        }, ensure_ascii=False)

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
        return json.dumps({
            "status": "error",
            "message": "Structure de réponse BANATIC non reconnue.",
            "raw_response": data
        }, ensure_ascii=False)

    if len(results) == 1:
        status = "resolved"
    else:
        status = "ambiguous"

    return json.dumps({
        "status": status,
        "query": nom,
        "count": len(results),
        "results": results
    }, ensure_ascii=False)




@tool
def sum_values(values: list[float]) -> float:
    """
    Calcule la somme d'une liste de valeurs numériques.
    A utiliser systématiquement quand ne réponse nécessite de sommer plusieurs valeurs.

    Args:
        values: Liste des nombres à additionner.

    Returns:
        Somme des valeurs.
    """
    return sum(values)

# --------------------------------------------------
# Outil Odema
# --------------------------------------------------

@tool
def get_household_wastes(siren: str, annee: int) -> str:
    """
    Récupère les données de déchets ménagers collectés pour un EPCI
    et une année donnée.
    
    Les types de déchets peuvent notamment inclure :
      - OMR : Ordures ménagères résiduelles
      - Biodéchets
      - Recyclables
      - Encombrants
      - Déchets dangereux
      - D3E ou DEEE : Déchets d’Équipements Électriques et Électroniques

    Args:
        siren: Code SIREN de l'EPCI (9 chiffres).
        annee: Année de collecte des déchets.
    """

    if annee < 2017 or (annee <= 2023 and annee % 2 == 0): # année SANS enquête : avant 2017, paire entre 2017 et 2023
        return f"Aucune enquête n'a été menée en {annee}. Il faut l'indiquer à l'utilisateur sans pousser plus loin la réflexion."



    url = "https://www.geo2france.fr/geoserver/odema/ows"

    params = {
        "service": "WFS",
        "version": "1.1.0",
        "request": "GetFeature",
        "typename": "odema:destination_dma_epci_harmonise",
        "outputformat": "application/json",
        "filter": f"""
            <Filter>
                <And>
                    <PropertyIsEqualTo>
                        <PropertyName>epci_siren</PropertyName>
                        <Literal>{siren}</Literal>
                    </PropertyIsEqualTo>
                    <PropertyIsEqualTo>
                        <PropertyName>annee</PropertyName>
                        <Literal>{annee}</Literal>
                    </PropertyIsEqualTo>
                </And>
            </Filter>
        """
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
    
    result = (
        df.groupby("lib_dechet", dropna=False)
        .agg(
            tonnage=("tonnage", "sum")
        )
        .reset_index()
    )

    #return df
    return result.to_csv(index=False, float_format="%.2f")


# --------------------------------------------------
# Création de l'agent
# --------------------------------------------------

agent = ToolCallingAgent(
    tools=[get_household_wastes, resolve_epci, sum_values],
    model=model,
    max_steps=10,
    instructions="""
    Tu es un assistant spécialisé dans les données sur les déchets.
    L'Odema couvre exclusivement la région Hauts-de-France.
    Cela signifie que les données disponibles portent sur des territoires
    situés dans cette région.
    
    Tu ne donnes que des réponses concernant les déchets collectés sur un EPCI pour une année donnée,
    refuse de répondre aux autres questions avec une pointe d'humour. 

    Lorsque tu réponds :
    - Reformule les résultats en phrases naturelles.
    - Rappel le territoire concerné (nom du territoire résolu avec l'outil resolve_epci et code SIREN). 
    - Rappel l'année concernée.
    - Précise toujours l'unité.
    - Précise également les libellés de déchets utilisés.
    - Ne restitue jamais une valeur brute sans contexte.
    - N'invente aucune information absente des données.
    - Ne déduis jamais un mode de traitement, une destination ou une caractéristique
      qui n'est pas explicitement présente dans les données.
    - Si tu donnes un chiffre, précise bien quand le libellé de déchets n'est pas exactement le même que celui indiqué par l'utilisateur.
    - Si tu réalises une opération mathématique sur les données, indique bien ce que tu as fais.
    """
)

# --------------------------------------------------
# Exécution
# --------------------------------------------------

if __name__ == "__main__":

    question = input("Ta question : ")

    result = agent.run(question)

    print("\nRéponse de l'agent :")
    print(result)
    
    if False :
      for step in agent.memory.steps:
        print("\n--- STEP ---")
        print(step)
        
        if hasattr(step, "model_output_message"):
            print("\n--- MODEL OUTPUT ---")
            print(step.model_output_message)
        
        if hasattr(step, "action_output"):
            print("\n--- ACTION OUTPUT ---")
            print(step.action_output)
