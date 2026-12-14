"""Test distribution metadata lookup."""

from __future__ import annotations

from importlib.metadata import version
from typing import TYPE_CHECKING

import pytest

from cx_Freeze import ConstantsModule, ModuleFinder

if TYPE_CHECKING:
    from tests.conftest import TempPackage

INSTALLATION = """\
{root}/model_backend.py
    __version__ = "{release}"
{root}/model_backend-{release}.dist-info/METADATA
    Metadata-Version: 2.1
    Name: model-backend
    Version: {release}
{root}/model_backend-{release}.dist-info/RECORD
    model_backend.py,,
"""


@pytest.mark.parametrize(
    ("first", "second", "expected"),
    [("local", "system", "1.0"), ("system", "local", "2.0")],
)
def test_distribution_search_order(
    tmp_package: TempPackage,
    monkeypatch: pytest.MonkeyPatch,
    first: str,
    second: str,
    expected: str,
) -> None:
    """Cache metadata from the same installation as the imported module."""
    tmp_package.create(INSTALLATION.format(root="local", release="1.0"))
    tmp_package.create(INSTALLATION.format(root="system", release="2.0"))
    monkeypatch.syspath_prepend(tmp_package.path / second)
    monkeypatch.syspath_prepend(tmp_package.path / first)

    assert version("model-backend") == expected
    finder = ModuleFinder(ConstantsModule())
    module = finder.include_module("model_backend")
    assert module is not None
    assert module.file == tmp_package.path / first / "model_backend.py"
    assert module.distribution is not None
    assert module.distribution.metadata["Version"] == expected
