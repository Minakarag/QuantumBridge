"""Pure domain layer.

Nothing in this package may import FastAPI, SQLAlchemy or any frontend code. The
assessment engine, migration validation, graph operations and templates operate on
plain dataclasses so that they can be tested and reused independently.
"""
