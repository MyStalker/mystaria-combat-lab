"""Effect registry. Add a small module implementing bonus/fire/after_double hooks."""
from . import berserker, dash_edge, mantis_blade, burning_edge

REGISTRY = {module.NAME: module for module in (berserker, dash_edge, mantis_blade, burning_edge)}
