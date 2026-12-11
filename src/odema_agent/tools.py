
from typing import Any
import duckdb
import pandas as pd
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



import json
from owslib.wfs import WebFeatureService
from owslib import fes
from owslib.etree import etree


class WfsDataTool: # Attention à la limite du nombre de résultat (pagination maxfeatures)
    _BINARY_OPS = {
        "=": fes.PropertyIsEqualTo,
        "!=": fes.PropertyIsNotEqualTo,
        ">": fes.PropertyIsGreaterThan,
        ">=": fes.PropertyIsGreaterThanOrEqualTo,
        "<": fes.PropertyIsLessThan,
        "<=": fes.PropertyIsLessThanOrEqualTo,
    }

    def __init__(self, url, layer, version="1.1.0", timeout=30):
        self.url = url
        self.layer = layer
        self.version = version
        self.wfs = WebFeatureService(url=url, version=version, timeout=timeout)

    def _build_condition(self, cond):
        field, op, value = cond["field"], cond["op"].lower(), cond.get("value")
        if op in self._BINARY_OPS:
            return self._BINARY_OPS[op](propertyname=field, literal=str(value))
        if op == "like":
            return fes.PropertyIsLike(propertyname=field, literal=str(value),
                                      wildCard="%", singleChar="_",
                                      escapeChar="\\", matchCase=False)
        if op == "between":
            return fes.PropertyIsBetween(propertyname=field,
                                         lower=str(value[0]), upper=str(value[1]))
        if op == "in":
            eqs = [fes.PropertyIsEqualTo(propertyname=field, literal=str(v))
                   for v in value]
            return fes.Or(eqs) if len(eqs) > 1 else eqs[0]
        if op == "isnull":
            return fes.PropertyIsNull(propertyname=field)
        raise ValueError(f"Opérateur non supporté : {op}")

    def _build_filter(self, conditions=None, combine="and", bbox=None, bbox_crs=None):
        parts = [self._build_condition(c) for c in (conditions or [])]
        if bbox:
            parts.append(fes.BBox(bbox, crs=bbox_crs))
        if not parts:
            return None
        combined = parts[0] if len(parts) == 1 else (
            fes.And(parts) if combine == "and" else fes.Or(parts))

        root = fes.FilterRequest().setConstraint(combined)   # sans tostring : un élément XML
        xml = etree.tostring(root, encoding="unicode")        # str garantie
        return xml

    # ---------- Requête ----------
    def get_data(self, conditions=None, combine="and", bbox=None, bbox_crs=None,
                 properties=None, max_features=100000, sort_by=None,
                 srs=None, output_format="application/json"):
        """
        conditions : liste de {"field", "op", "value"}
        bbox       : (minx, miny, maxx, maxy), dans bbox_crs (ex. "urn:ogc:def:crs:EPSG::2154")
        properties : liste de champs à retourner (réduit le volume)
        """
        kwargs = dict(typename=self.layer, outputFormat=output_format,
                      maxfeatures=max_features)
        flt = self._build_filter(conditions, combine, bbox, bbox_crs)
        if flt:
            kwargs["filter"] = flt
        if properties:
            kwargs["propertyname"] = properties
        if sort_by:
            kwargs["sortby"] = sort_by
        if srs:
            kwargs["srsname"] = srs

        resp = self.wfs.getfeature(**kwargs)
        return json.loads(resp.read())   # GeoJSON (dict)



class WFSDataset():

    def __init__(self, layername, url="https://www.geo2france.fr/geoserver/odema/ows"):
        self.url = url
        self.layername = layername

        self.data = self._fetch()

    def _fetch(self):
        r = WfsDataTool(url=self.url, layer=self.layername).get_data()
        features = r.get('features')
        records = [ #geosjon2json
            feature.get("properties", {})
            for feature in features
        ]
        return pd.DataFrame(records)

    def query(self, sql):
        con = duckdb.connect(":memory:")

        try:
            con.register("data", self.data) # A vérifier, doit permettre d'éviter le blocage en cas d'exectuion concurrente
            result = con.execute(sql).fetchdf()
            return result.to_dict("records")
        finally:
            con.close()