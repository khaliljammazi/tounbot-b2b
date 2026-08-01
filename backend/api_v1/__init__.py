"""Versioned API."""

from flask import Blueprint

v1_bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")
