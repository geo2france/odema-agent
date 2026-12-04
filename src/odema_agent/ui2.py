import io

import gradio as gr
from PIL import Image
from smolagents.gradio_ui import stream_to_gradio

from odema_agent import agent_odema
from odema_agent.charts import CHARTS

agent = agent_odema.agent


"""
UI permettant d'afficher les graphiques générés par l'agent
"""


primary = gr.themes.Color(
    c50="#fdf8f4",
    c100="#f8eee5",
    c200="#f0ddcc",
    c300="#e8cbb3",
    c400="#e2bd9e",
    c500="#ddaf8e",
    c600="#c99573",
    c700="#aa795c",
    c800="#8b624a",
    c900="#704e3b",
    c950="#493326",
)

theme = gr.themes.Default(
    primary_hue=primary,
)

def _messages_graphiques(deja_affiches: int):
    """Messages image pour les graphiques ajoutés depuis le dernier appel."""
    pngs = list(CHARTS.values())
    msgs = [
        gr.ChatMessage(
            role="assistant",
            content=gr.Image(Image.open(io.BytesIO(png))),
            metadata={"status": "done"},
        )
        for png in pngs[deja_affiches:]
    ]
    return msgs, len(pngs)

def repondre(message, history):
    CHARTS.clear()

    history = history + [
        gr.ChatMessage(role="user", content=message,
                       metadata={"status": "done"})
    ]
    yield history, ""

    affiches = 0
    graphiques_en_attente = []

    try:
        for msg in stream_to_gradio(
            agent,
            task=message,
            reset_agent_memory=False
        ):
            if isinstance(msg, gr.ChatMessage):
                history.append(msg)

            elif isinstance(msg, str):
                msg = msg.replace("<", r"\<").replace(">", r"\>")
                derniere = history[-1]

                if (derniere.metadata or {}).get("status") == "pending":
                    derniere.content = msg
                else:
                    history.append(
                        gr.ChatMessage(
                            role="assistant",
                            content=msg,
                            metadata={"status": "pending"},
                        )
                    )

            # On récupère les graphiques, mais on ne les affiche pas encore
            nouveaux, affiches = _messages_graphiques(affiches)
            graphiques_en_attente.extend(nouveaux)

            yield history, ""

        # Fin du traitement : rattachement des graphiques à la réponse finale
        if graphiques_en_attente:
            history.extend(graphiques_en_attente)

        yield history, ""

    except Exception as e:
        history.append(
            gr.ChatMessage(
                role="assistant",
                content=f"Erreur pendant l'exécution de l'agent : {e}",
                metadata={"status": "done"},
            )
        )
        yield history, ""

def reinitialiser():
    agent.memory.reset()
    CHARTS.clear()
    return [], ""


with gr.Blocks(title="Agent Odema", theme=theme) as demo:
    gr.Markdown(f"## Agent Odema\nQuestions sur les DMA collectés. ( Model: _{agent.model.model_id}_ )")
    bot = gr.Chatbot(height=550)
    box = gr.Textbox(placeholder="Pose ta question…", show_label=False)
    with gr.Row():
        envoyer = gr.Button("Envoyer", variant="primary")
        effacer = gr.Button("Nouvelle conversation")

    box.submit(repondre, [box, bot], [bot, box])
    envoyer.click(repondre, [box, bot], [bot, box])
    effacer.click(reinitialiser, None, [bot, box])

# Une seule requête à la fois : CHARTS est global et l'agent a un état (mémoire)
demo.queue(default_concurrency_limit=1)

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, share=False)