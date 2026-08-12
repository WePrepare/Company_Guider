"""Shared backend core: settings, database session, module registry.

Every module package imports from here rather than duplicating wiring, so
there is exactly one definition of how we connect to the database and one
registry of what the modules are.
"""
