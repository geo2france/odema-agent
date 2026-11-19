from smolagents import GradioUI
from odema_agent import agent_odema

agent = agent_odema.agent


if __name__ == "__main__":
    GradioUI(agent).launch(
        server_name="0.0.0.0",
        server_port=7860,
        share=False,
    )