"""Data sources blueprint."""
from .routes import connect_datasources


def connect(app):
    connect_datasources(app)
