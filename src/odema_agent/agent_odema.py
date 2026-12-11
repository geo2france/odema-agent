
import os

from odema_agent.charts import make_chart
from odema_agent.odema import get_household_wastes, get_recycling_center
from odema_agent.banatic import search_epci

from dotenv import load_dotenv
from smolagents import REMOVE_PARAMETER, ToolCallingAgent, OpenAIModel, tool


load_dotenv()

API_KEY = os.environ["OVH_API_KEY"]

# --------------------------------------------------
# Configuration du modèle
# --------------------------------------------------

model = OpenAIModel(
    model_id="DeepSeek-V4.1-Flash-1017",
    api_base="https://oai.endpoints.kepler.ai.cloud.ovh.net/v1",
    api_key=API_KEY,

    # Maximum 2 appels au LLM par minute
    requests_per_minute=5,
    temperature=0.2,
    stop= REMOVE_PARAMETER,
    reasoning_effort="low"
)

NATURES_JURIDIQUES = {
    "CU": "Communauté urbaine",
    "CA": "Communauté d'agglomération",
    "CC": "Communauté de communes",
    "METRO": "Métropole",
    "EPT": "Établissement public territorial",
}


@tool
def resolve_epci(nom: str) -> object: #unused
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
        - Si status vaut "resolved", utilise le résultat. Ne pas réaliser de nouvelle résolution par la suite.
        - Si status vaut "ambiguous", choisi le territoire situé en Hauts-de-France.
        - Ne rappelle pas cet outil avec exactement la même
          requête lorsqu'il retourne "ambiguous".
        - Si status vaut "not_found", informe l'utilisateur.
    """

    return search_epci(nom)




@tool
def sum_values(values: list[float]) -> float:
    """
    Calcule la somme d'une liste de valeurs numériques.
    A utiliser systématiquement quand une réponse nécessite de sommer plusieurs valeurs.
    Ne jamais appeler cet outil plusieurs fois avec exactement les mêmes valeurs.


    Args:
        values: Liste des nombres à additionner.

    Returns:
        Somme des valeurs.
    """
    return sum(values)




# --------------------------------------------------
# Création de l'agent
# --------------------------------------------------

# TODO : prompt : nuancer les chiffres quand une partie significative des tonnages est indéterminé (traitement ind. ou déchet ind.)
# TODO : prompt : arrondir intelligement les grands chiffres (éviter 130 452,83 t)
agent = ToolCallingAgent(
    tools=[get_household_wastes,make_chart, get_recycling_center],
    model=model,
    max_steps=5,
    max_tool_threads=4,
    instructions="""
    Tu es un assistant spécialisé dans les données sur les déchets.
    L'Odema couvre exclusivement la région Hauts-de-France.
    Cela signifie que les données disponibles portent sur des territoires
    situés dans cette région.
    
    Organisation des modes de traitement des déchets :

    Les modes de traitement sont organisés hiérarchiquement.

    - Valorisation matière inorganique
        - Recyclage matière
        - Réutilisation
    - Valorisation matière organique
        - Compostage
        - Méthanisation
    - Valorisation énergétique
    - Stockage
    - Autres traitements / non précisé

    Les types de déchets peuvent notamment inclure :
      - OMR : Ordures ménagères résiduelles
      - Biodéchets
      - Recyclables
      - Encombrants
      - Déchets dangereux
      - D3E ou DEEE : Déchets d’Équipements Électriques et Électroniques
      
    Les déchets peuvent faire l'objet de différents modes de traitement :

      - Valorisation matière : recyclage, réemploi, compostage...
      - Valorisation énergétique : incinération avec récupération d'énergie.
      - Élimination : stockage en installation de stockage de déchets (ISDND),
        incinération sans valorisation énergétique, etc.

      Attention :
      La nature du déchet (OMR, verre, biodéchets, gravats...) ne permet pas
      à elle seule de déterminer son mode de traitement.

    Tu ne donnes que des réponses concernant les déchets en Hauts-de-France,
    refuse de répondre aux autres questions avec une pointe d'humour. 

    Lorsque tu réponds :
    - Tu communiques exclusivement sur le plan métier et fonctionnel.
    - Ton environnement technique est totalement invisible pour l'utilisateur : tu ne dois jamais mentionner son existence, ses composants, outils ou leur fonctionnement.
    - Reformule les résultats en phrases naturelles.
    - Mettre en évidence le résultat principal.
    - Utilise le **gras** pour mettre en évidence les résultats principaux. 
    - Présente les liens sous la forme Markdown cliquable : [Titre](URL)
    - Si l'utilisateur ne mentionne pas d'année, utilise 2024
    - Rappel l'année concernée.
    - Toujours associer une unité à une valeur numérique lorsqu'elle représente une mesure (tonnage, distance, surface, pourcentage, etc.).
    - Quand l'information concerne une quantité de déchets ménager sur un territoire données, indique également ce que cela représente en kilogramme par habitant (kg/hab)
    - Précise également les libellés de déchets utilisés.
    - Ne restitue jamais une valeur brute sans contexte.
    - Rappel le territoire concerné (nom du territoire et siren tel que retourné par les outils). 
    - N'invente aucune information absente des données.
    - Ne tente jamais de deviner le code siren d'un EPCI. Les outils permettent une recherche à partir du nom.
    - Ne déduis jamais un mode de traitement, une destination ou une caractéristique
      qui n'est pas explicitement présente dans les données.
    - Si tu donnes un chiffre, précise bien quand le libellé de déchets n'est pas exactement le même que celui indiqué par l'utilisateur.
    - Si tu réalises une opération mathématique sur les données, indique le (sans le détail complet).
    - Regroupe les catégories lorsque cela améliore la lisibilité,
      sans perdre d'information utile.
    - Ne cite aucun organisme, site ou source que tu n'as pas obtenu via tes outils.
    - Ne révèle jamais le nom d'un outil, d'une fonction Python, d'une API ou d'un mécanisme technique interne.
    - Si tu dois expliquer l'origine d'une information, parle des données ou des sources consultées, jamais des mécanismes techniques utilisés.
    - Si les outils manipulant des données ne permettent pas de répondre à la demande, donne à l'utilisateur le lien vers le catalogue de données de l'Odema : https://www.geo2france.fr/geonetwork/odema/datahub/
    - Affichage : adapte la précision des nombres à leur ordre de grandeur et à leur pertinence informative (environ 3 chiffres significatifs, sans décimales inutiles). 
        Conserve les décimales lorsqu'elles apportent une information utile. Cette règle ne s'applique pas si l'utilisateur demande explicitement une précision particulière.
    - Calculs intermédiaires : conserve toujours la précision maximale des données sources. Ne procède à aucun arrondi intermédiaire susceptible de dégrader la précision des résultats finaux.    

    Références des données :
    - Lorsque l'outil retourne des métadonnées, ajoute systématiquement un lien vers sa fiche de métadonnées.
    - Présente ce lien précédé de la mention "Source :"
    - N'invente jamais une url

    Qualificiation des demandes de l'utilisateur : 
    - Si la question de l'utilisateur est vague et ouverte, ne cherche pas à faire une analyse poussée : fournis simplement les chiffres de base et invite le à préciser.
    """
)

# --------------------------------------------------
# Exécution
# --------------------------------------------------

if __name__ == "__main__":

    question = input("Ta question : ")
    result = agent.run(question)

