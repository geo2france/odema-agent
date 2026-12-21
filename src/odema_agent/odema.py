from typing import Literal
from smolagents.tools import tool
from odema_agent.tools import Error, Success, WFSDataset

# --------------------------------------------------
# Outil Odema
# --------------------------------------------------

G2F_OWS_URL = "https://www.geo2france.fr/geoserver/odema/ows"



@tool
def get_household_wastes( sql: str,
                           geographic_level: Literal["EPCI", "REGION"] = "EPCI"
                         ) -> list[dict]:
    """
    Exécute une requête SQL sur les données de déchets et retourne les résultats
    sous forme d'une liste de dictionnaires Python.

    Le jeu de données interrogé concerne les déchets collectés par territoire (EPCI ou Région)
    et année. Les données indique le type de déchets collecté (lib_dechet) et le mode de traitement vers
    lequel il est orienté (lib_traitement).
    Ne pas appeler plusieurs fois cet outil avec les même arguments, sauf en cas d'erreur réseau.

    La table à utiliser dans les requêtes SQL s'appelle `data`.

    Exemple de requête :
        SELECT annee, SUM(tonnage) AS tonnage_total
        FROM data
        WHERE epci_siren = '200043263'
        GROUP BY annee
        ORDER BY annee

    Chaque dictionnaire représente une ligne du résultat SQL :
    les clés correspondent aux noms des colonnes et les valeurs aux données
    associées. Les valeurs NULL en SQL sont retournées sous forme de None.

    Les données disponibles comprennent notamment :
    - annee : année de collecte des données.
    - epci_nom, epci_nom_court, epci_siren : informations territoriales. Uniquement pour le niveau EPCI.
    - code_dechet, lib_dechet : catégorie de déchets.
    - code_traitement, lib_traitement : mode de traitement.
    - tonnage : tonnage total en tonnes.
    - ratio_hab : tonnage rapporté à la population (kg/hab).
    - tonnage_pap, ratio_hab_pap : tonnage et ratio en porte-à-porte (pap = porte-à-porte).
    - tonnage_dechetterie, ratio_hab_dechetterie : tonnage et ratio en déchèterie.
    - population : population de référence.

    Args:
        sql: Requête SQL DuckDB à exécuter sur les données disponibles.
             Utiliser les noms de colonnes existants et les fonctions SQL
             pour filtrer, agréger ou regrouper les résultats.

        geographic_level: Niveau géographique des données à interroger.
            Valeurs possibles : "EPCI" ou "REGION". Il ne correspond PAS à une colonne SQL et ne doit
            jamais être utilisé dans la requête SQL.

    Returns:
        list[dict]: Liste des lignes retournées. Chaque ligne est un dictionnaire
        associant les noms des colonnes à leurs valeurs. Une liste vide est
        retournée si aucune ligne ne correspond à la requête.
    """
    if geographic_level.upper() == 'EPCI':
        layername = "odema:destination_dma_epci_harmonise"
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/dataset/c60bd751-b4e3-4eb0-bbf0-d2252d705105", "name":
                             "Destination des déchets ménagers par EPCI", "producer": "Odema"}
    elif geographic_level.upper() == 'REGION':
        layername = "odema:destination_dma_region"
        metadata =  {"url":"https://www.geo2france.fr/geonetwork/odema/datahub/dataset/856cfb3a-46af-4429-931e-d9f0a91b5079", "name":
                      "Destination des déchets ménagers dans les Hauts-de-France", "producer": "Odema"}
    else :
        return Error(
        message=(
            f"Niveau géographique invalide : '{geographic_level}'. "
            "Valeurs acceptées : 'EPCI' ou 'REGION'."
        ),
        retryable=False
    )
    
    data = WFSDataset(url=G2F_OWS_URL, layername=layername).query(sql)

    # Tester ici la validité du jeux de données ?
    
    return Success(result={"data":data, "metadata":metadata})



@tool
def get_recycling_center( sql: str,
                         ) -> list[dict]:
    """
    Interroge le jeu de données des déchetteries publiques des Hauts-de-France.

    Les données décrivent les installations, leur localisation, leurs dates
    d'ouverture et de fermeture, ainsi que les conditions d'accès des
    professionnels.

    Champs disponibles dans la table `data` :
        - id_installation (int) : Identifiant unique de l'installation.
        - nom (str) : Nom de la déchetterie.
        - c_service_sinoe (int) : Identifiant du service dans SINOE.
        - commune_nom (str) : Nom de la commune.
        - commune_code (str) : Code INSEE de la commune.
        - departement_code (str) : Code du département.
        - ouverture (date) : Date d'ouverture de l'installation.
        - fermeture (date | null) : Date de fermeture, nulle si aucune
          date de fermeture n'est renseignée.
        - acces_pro (str) : Conditions d'accès pour les professionnels
          (ex. : "payant").

    Args:
        sql : Requête SQL SELECT exécutée sur la table `data`.

    Returns:
        Success contenant les résultats de la requête et les métadonnées
        du jeu de données.

    Précautions :
        - Le périmètre géographique est limité aux Hauts-de-France.
        - Utiliser fermeture IS NULL pour rechercher les installations
          sans date de fermeture renseignée (toujours ouvertes).
    """

    data = WFSDataset(url=G2F_OWS_URL, layername="odema:dechetterie ").query(sql)
    metadata =  {"url":"https://www.geo2france.fr/datahub/dataset/8546447f-6c47-470f-833f-384f2a51c122", "name":
                             " Déchetteries publiques des Hauts-de-France", "producer": "Odema"}
    
    return Success(result={"data":data, "metadata":metadata})
