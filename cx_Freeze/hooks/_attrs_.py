"""Hooks triggered by finder when attrs package is included."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cx_Freeze.module import Module, ModuleHook

if TYPE_CHECKING:
    from cx_Freeze.finder import ModuleFinder


__all__ = ["Hook"]


class Hook(ModuleHook):
    """The Hook class for attrs."""

    def attrs(
        self,
        finder: ModuleFinder,
        module: Module,  # noqa: ARG002
    ) -> None:
        """Include imported modules in a deferred manner."""
        # Required for attrs 26.2.0
        finder.include_module("attrs.converters")
        finder.include_module("attrs.validators")
