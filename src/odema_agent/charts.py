import io

import matplotlib
matplotlib.use("Agg")  # pas de GUI : Gradio exécute le tool dans un thread
import matplotlib.pyplot as plt
from smolagents.tools import tool

CHARTS: dict[str, bytes] = {}  # canal latéral pour les images


@tool
def make_chart(x: list, y: list[float]) -> str:
    """
    Génère un graphique en courbes à partir de deux listes de données.
    Le graphique est affiché automatiquement à l'utilisateur.

    Args:
        x: Valeurs de l'axe des abscisses (années, catégories, etc.).
        y: Valeurs numériques associées à chaque valeur de x.

    Returns:
        Confirmation que le graphique a été généré et affiché.
    """
    if not x or len(x) != len(y):
        raise ValueError(
            f"x et y doivent être non vides et de même longueur "
            f"(reçu {len(x)} et {len(y)})."
        )

    fig, ax = plt.subplots()
    ax.bar([str(v) for v in x], y)
    ax.set_title("Évolution")
    ax.grid(True)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)

    chart_id = f"chart_{len(CHARTS) + 1}"
    CHARTS[chart_id] = buf.getvalue()
    return f"{chart_id} généré et déjà affiché à l'utilisateur."