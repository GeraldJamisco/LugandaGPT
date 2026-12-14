"""Localhost inference facade for LugandaGPT (hosted Sunbird backend)."""

from .server import InferenceService, create_server

__all__ = ["InferenceService", "create_server"]
