from odema_agent.ui2 import demo
import os

try:
    APP_PASSWORD = os.environ["APP_PASSWORD"]
except KeyError:
    raise RuntimeError(
        "Missing required environment variable: APP_PASSWORD. "
        "Please set it before starting the application."
    )

demo.launch(server_name="0.0.0.0", server_port=7860, auth=('odema', APP_PASSWORD))
