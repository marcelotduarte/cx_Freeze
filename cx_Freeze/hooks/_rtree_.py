"""Hooks triggered by finder when rtree package is included."""

from __future__ import annotations

import os
import sys
from importlib.machinery import SourceFileLoader
from pathlib import Path
from typing import TYPE_CHECKING

from cx_Freeze._compat import IS_MINGW, IS_WINDOWS
from cx_Freeze.module import Module, ModuleHook

if TYPE_CHECKING:
    from cx_Freeze.finder import ModuleFinder


__all__ = ["Hook"]


class Hook(ModuleHook):
    """The Hook class for rtree.

    Tested rtree versions of pypi from 1.0.1 to 1.4.1
    """

    def rtree_finder(self, finder: ModuleFinder, module: Module) -> None:
        if IS_MINGW:
            bin_dir = Path(sys.base_prefix, "bin")
            for source in bin_dir.glob("libspatialindex_c-*"):
                target = f"lib/{source.name}"
                finder.lib_files[source] = target
        dist = module.root.distribution
        if dist and dist.installer == "conda":
            if IS_WINDOWS:
                bin_dir = Path(sys.base_prefix, "Library", "bin")
                mask = "spatialindex_c-*.dll"
            else:
                bin_dir = Path(sys.base_prefix, "lib")
                mask = "libspatialindex_c.*"
            for src in bin_dir.glob(mask):
                source = src.resolve()
                target = f"lib/{source.name}"
                finder.lib_files[source] = target
        spatialindex = None
        for source, target in finder.lib_files.items():
            if source.name.startswith(("spatialindex", "libspatialindex")):
                finder.include_files(source, target)
                spatialindex = os.path.normpath(target)
                break
        if spatialindex is None:
            return

        loader = module.loader
        if not isinstance(loader, SourceFileLoader):
            return
        source_code = loader.get_source(module.name)
        if source_code is None:
            return
        source_code = source_code.replace(
            "_candidates = []", f"_candidates = [_sys_prefix/{spatialindex!r}]"
        )
        module.code = loader.source_to_code(
            source_code,
            loader.get_filename(module.name),
            _optimize=finder.optimize,
        )

    def rtree_index(self, _finder: ModuleFinder, module: Module) -> None:
        module.ignore_names.add("numpy")
