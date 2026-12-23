"""ercluster API: backend of a student community in Rome.

Layout (dependencies point inward):

    features/<name>/  router -> service -> models (+ schemas)
    integrations/     adapters for the 42 Intra and GitHub
    core/             configuration, database, security, errors, middleware
"""

__all__ = ["__version__"]

__version__ = "0.1.0"
