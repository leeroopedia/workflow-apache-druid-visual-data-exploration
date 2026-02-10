"""Visualization module definitions and registry.

Each module type defines its parameter schema and output formatting.
"""

from src.modules.module_registry import ModuleDefinition, ModuleRegistry

__all__ = ["ModuleDefinition", "ModuleRegistry"]
