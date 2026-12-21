import io
from typing import Literal

import matplotlib
matplotlib.use("Agg")  # pas de GUI : Gradio exécute le tool dans un thread
import matplotlib.pyplot as plt
from smolagents.tools import tool

CHARTS: dict[str, bytes] = {}  # canal latéral pour les images

ODEMA_PALETTE = [
    "#DDAF8E",  # Terracotta
    "#AFC8B5",  # Sauge
    "#AFC6D8",  # Bleu
    "#D9C3D9",  # Mauve
    "#E8D59B",  # Sable
    "#D9A6A6",  # Rose
    "#B9B6D8",  # Lavande
    "#B8C9C1",  # Vert d'eau
]

plt.rcParams["axes.prop_cycle"] = plt.cycler(color=ODEMA_PALETTE)

@tool
def make_chart(x: list,
               y: list[float], 
               chart_type: Literal["bar", "line", "pie"] = 'bar', 
               title: str = None) -> str:
    """
    Génère un graphique en courbes à partir de deux listes de données.
    Le graphique est affiché automatiquement à l'utilisateur.

    Args:
        x: Valeurs de l'axe des abscisses (années, catégories, etc.).
        y: Valeurs numériques associées à chaque valeur de x.
        title: Titre du graphique
        chart_type: Type de graphique à générer :
            - "bar" : diagramme en barres.
            - "line" : graphique en courbes.
            - "pie" : diagramme circulaire (camenbert).

    Returns:
        Confirmation que le graphique a été généré et affiché.
    """
    if not x or len(x) != len(y):
        raise ValueError(
            f"x et y doivent être non vides et de même longueur "
            f"(reçu {len(x)} et {len(y)})."
        )

    fig, ax = plt.subplots()

    if chart_type=='bar' or chart_type is None :
        ax.bar([str(v) for v in x], y)
    elif chart_type=='line':
        ax.plot([str(v) for v in x], y)
    elif chart_type=='pie':
        ax.pie(y, labels=x)

    ax.set_title(title)
    ax.grid(False)

    fig.text(
        0.99, 0.01,
        "Visualisation générée automatiquement",
        ha="right",
        va="bottom",
        fontsize=8,
        color="#888888",
        style="italic"
    )

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)

    chart_id = f"chart_{len(CHARTS) + 1}"
    CHARTS[chart_id] = buf.getvalue()
    return f"{chart_id} généré et déjà affiché à l'utilisateur."