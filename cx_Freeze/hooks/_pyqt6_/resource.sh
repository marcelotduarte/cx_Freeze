#!/bin/bash
# NOTE: pyqt6 does not have pyrcc5, so use pyside6-rcc

# Get script directory
THIS_DIR=$(dirname "${BASH_SOURCE[0]}")

pushd "$THIS_DIR" >/dev/null || exit
pyside6-rcc resource.qrc | sed '0,/PySide6/s//PyQt6/' > _resource.py
popd >/dev/null || exit
