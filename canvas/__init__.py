"""Canvas blueprint — mounts all canvas-related routes."""
from .routes import connect_canvas
from .widgets import connect_widgets
from .chat import connect_chat
from .text_blocks import connect_text_blocks
from .proxy import connect_proxy


def connect(app):
    connect_canvas(app)
    connect_widgets(app)
    connect_chat(app)
    connect_text_blocks(app)
    connect_proxy(app)
