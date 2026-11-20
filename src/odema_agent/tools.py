
from typing import Any

""" A utiliser pour standardiser le retour des outils.
exemple : 

if data is None :
    return NoData(message="Le territoire n'a pas pu être trouvé")
else :
    return Success(result=data)
"""

def ToolResult(
    status: str,
    message: str,
    retryable: bool = False,
    result: Any = None,
) -> dict:
    
    response = {
        "status": status,
        "retryable": retryable,
        "message": message,
    }

    if result is not None:
        response["result"] = result

    return response


def Success(result: Any, message: str = "Opération réussie") -> dict:
    return ToolResult("success", message, result=result)


def NoData(
    message: str = "Aucune donnée disponible",
    retryable: bool = False,
) -> dict:
    return ToolResult("no_data", message, retryable)


def NotFound(
    message: str = "Ressource introuvable",
    retryable: bool = False,
) -> dict:
    return ToolResult("not_found", message, retryable)


def Ambiguous(
    results: list,
    message: str = "Plusieurs résultats possibles. Une précision est nécessaire.",
    retryable: bool = True,
) -> dict:
    return ToolResult(
        "ambiguous",
        message,
        retryable,
        result=results
    )

def InvalidParameter(
    message: str = "Paramètre invalide",
    retryable: bool = True,
) -> dict:
    return ToolResult("invalid_parameter", message, retryable)


def Error(
    message: str = "Une erreur est survenue",
    retryable: bool = False,
) -> dict:
    return ToolResult("error", message, retryable)
