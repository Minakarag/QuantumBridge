"""Application services: orchestrate persistence and the pure domain layer.

Services raise :mod:`quantumbridge.services.errors` exceptions, which the API layer
translates into HTTP responses. They never import FastAPI.
"""
