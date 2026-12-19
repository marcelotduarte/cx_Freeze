#!/bin/bash

# Usage
if [ -n "$1" ] && [ "$1" == "--help" ]; then
    echo "Usage:"
    echo "$0 [--dev][--doc][--tests]"
    echo "Where:"
    echo "  --dev   Install additional packages for development."
    echo "  --doc   Install additional packages for documentation."
    echo "  --tests Install additional packages to run 'pytest'."
    exit 1
fi

# Get script directory (without using /usr/bin/realpath)
THIS_DIR=$(dirname "${BASH_SOURCE[0]}")
CI_DIR=$(cd "$THIS_DIR" && pwd)

# Detect environment. For mingw and conda environments, python is not required
# to be installed, but will be installed by this script.
IS_CONDA="0"
IS_MINGW="0"
IS_UV="0"
IS_WINDOWS="0"
if [ -n "$CONDA_EXE" ]; then
    IS_CONDA="1"
elif which python &>/dev/null; then
    PY_PLATFORM=$(python -c "import sysconfig; print(sysconfig.get_platform(), end='')")
    IS_WINDOWS=$([[ $PY_PLATFORM == win* ]] && echo "1")
    IS_MINGW=$([[ $PY_PLATFORM == mingw* ]] && echo "1")
    if ! [ "$IS_MINGW" == "1" ]; then
        IS_UV="1"
    fi
    python "$CI_DIR/requirements.py"
else
    if [ -n "$MINGW_PACKAGE_PREFIX" ]; then
        IS_MINGW="1"
    else
        echo "error: Python is required."
        exit 1
    fi
fi

# Install/update dev tools (including uv if required)
INSTALL_DIR="$HOME/bin"
mkdir -p "$INSTALL_DIR"

TOP_DIR=$(dirname "$CI_DIR")
pushd "$TOP_DIR" >/dev/null || exit

INSTALL_DEV=""
INSTALL_DOC=""
INSTALL_TESTS=""
while [ -n "$1" ]; do
    if [ "$1" == "--dev" ]; then
        INSTALL_DEV="1"
    elif [ "$1" == "--doc" ]; then
        INSTALL_DOC="1"
    elif [ "$1" == "--tests" ]; then
        INSTALL_TESTS="1"
    else
        echo "WARNING: invalid option '$1'"
    fi
    shift
done

echo "::group::Install dependencies and build tools"
if [ "$IS_CONDA" == "1" ]; then
    # Cleanup
    $CONDA_EXE config --remove-key solver 2>/dev/null || true
    $CONDA_EXE config --remove channels conda-pypi 2>/dev/null || true
    $CONDA_EXE clean --all --quiet --yes 2>/dev/null || true
    # Python
    if ! which python &>/dev/null; then
        $CONDA_EXE install -c conda-forge -S python --quiet --yes
    fi
    ABI_THREAD=$(python -c "import sysconfig; print(sysconfig.get_config_var('abi_thread') or '', end='')")
    PY_PLATFORM=$(python -c "import sysconfig; print(sysconfig.get_platform(), end='')")
    IS_MACOS_X64=$([[ $PY_PLATFORM == macosx-*-x86_64 ]] && echo "1")
    # Install rattler-solver for faster solves
    echo "Update conda to use rattler-solver with conda-pypi plugin"
    $CONDA_EXE install -n base "conda>=26.5" --quiet --yes
    if ! [ "$IS_MACOS_X64" == "1" ]; then
        $CONDA_EXE self update --allow-channel-changes --quiet --yes
    fi
    $CONDA_EXE config --set solver rattler

    # Packages to install
    pkgs=("python-build")

    # Add metapackage python-freethreading or python-gil
    if [ "$ABI_THREAD" == "t" ]; then
        pkgs+=("python-freethreading")
    else
        pkgs+=("python-gil")
    fi

    # Dependencies of the project
    if [ -f requirements.txt ]; then
        SYS_PLATFORM=$(python -c "import sys; print(sys.platform, end='')")
        while read -r line; do
            if [[ $line != *sys_platform* ]] || \
               [[ $line == *sys_platform*==*${SYS_PLATFORM}* ]]; then
                name=$(echo "$line" | awk -F '[><=]+' '{ print $1 }')
                if [ "$name" == "cx-logging" ]; then name="cx_logging"; fi
                if [ "$name" == "lief" ]; then name="py-lief"; fi
                if ! printf '%s\0' "${pkgs[@]}" | grep -Fxqz -- "$name"; then
                    pkgs+=("$name")
                fi
            fi
        done < requirements.txt
    fi

    # Dependencies for 'dev'
    if [ -f requirements-dev.txt ]; then
        SYS_PLATFORM=$(python -c "import sys; print(sys.platform, end='')")
        while read -r line; do
            if [[ $line != *sys_platform* ]] || \
               [[ $line == *sys_platform*==*${SYS_PLATFORM}* ]]; then
                name=$(echo "$line" | awk -F '[><=]+' '{ print $1 }')
                if [ "$name" == "cibuildwheel" ]; then continue; fi
                if ! printf '%s\0' "${pkgs[@]}" | grep -Fxqz -- "$name"; then
                    pkgs+=("$name")
                fi
            fi
        done < requirements-dev.txt
    fi

    # Dependencies for 'tests'
    if [ "$INSTALL_TESTS" == "1" ] && [ -f tests/requirements.txt ]; then
        while read -r line; do
            name=$(echo "$line" | awk -F '[><=]+' '{ print $1 }')
            if [ "$name" == "cx-freeze" ]; then name="cx_freeze"; fi
            pkgs+=("$name")
        done < tests/requirements.txt
    fi

    # add setuptools
    found=false
    for pkg in "${pkgs[@]}"; do
        if [[ $pkg == setuptools* ]]; then
            found=true
            break
        fi
    done
    if [ "$found" == false ]; then
        pkgs+=("setuptools")
    fi

    echo "Install packages"
    echo "${pkgs[@]}"
    $CONDA_EXE install -c conda-forge -S "${pkgs[@]}" --quiet --yes
elif [ "$IS_MINGW" == "1" ]; then
    # Packages to install
    pkgs=(
      "${MINGW_PACKAGE_PREFIX}-ca-certificates"
      "${MINGW_PACKAGE_PREFIX}-cc"
      "${MINGW_PACKAGE_PREFIX}-tools"
      "${MINGW_PACKAGE_PREFIX}-python"
      "${MINGW_PACKAGE_PREFIX}-python-build"
      "${MINGW_PACKAGE_PREFIX}-python-installer"
      "${MINGW_PACKAGE_PREFIX}-python-setuptools"
    )

    # Dependencies of the project
    if [ -f requirements.txt ]; then
        while read -r line; do
            if [[ $line != *sys_platform* ]] || \
               [[ $line == *sys_platform*==*win32* ]]; then
                name=$(echo "$line" | awk -F '[><=]+' '{ print $1 }')
                if [ "$name" == "python-msilib" ]; then name="msilib"; fi
                if ! printf '%s\0' "${pkgs[@]}" | grep -Fxqz -- "$name"; then
                    pkgs+=("$MINGW_PACKAGE_PREFIX-python-$name")
                fi
            fi
        done < requirements.txt
    fi

    # Dependencies for 'dev'
    if [ -f requirements-dev.txt ]; then
        while read -r line; do
            if [[ $line != *sys_platform* ]] || \
               [[ $line == *sys_platform*==*win32* ]]; then
                name=$(echo "$line" | awk -F '[><=]+' '{ print $1 }')
                if [ "$name" == "cibuildwheel" ]; then continue; fi
                if [ "$name" == "prek" ]; then
                    pkgs+=("$MINGW_PACKAGE_PREFIX-$name")
                    continue
                fi
                if ! printf '%s\0' "${pkgs[@]}" | grep -Fxqz -- "$name"; then
                    pkgs+=("$MINGW_PACKAGE_PREFIX-python-$name")
                fi
            fi
        done < requirements-dev.txt
    fi

    # Dependencies for 'tests'
    if [ "$INSTALL_TESTS" == "1" ] && [ -f tests/requirements.txt ]; then
        while read -r line; do
            name=$(echo "$line" | awk -F '[><=]+' '{ print $1 }')
            pkgs+=("$MINGW_PACKAGE_PREFIX-python-$name")
        done < tests/requirements.txt
    fi

    echo "Install packages"
    pacman -S --needed --noconfirm --quiet "${pkgs[@]}"
else
    export UV_NO_SYNC="1"
    if [ "$CI" == "true" ]; then
        if [ "$IS_WINDOWS" == "1" ]; then
            export UV_LINK_MODE=copy
        fi
    elif which uv &>/dev/null; then
        uv self -q update
    fi
    if ! which uv &>/dev/null; then
        curl -LsSf https://astral.sh/uv/install.sh | \
            env UV_INSTALL_DIR="$INSTALL_DIR" sh
    fi

    # Dependencies of the project
    echo "Install packages"
    if [ "$INSTALL_TESTS" == "1" ]; then
        # including pytest and dependencies
        uv pip install --upgrade -r pyproject.toml --group tests
    else
        uv pip install --upgrade -r pyproject.toml
    fi

    # Install dev tools
    PY_VER_FOR_TOOLS="3.14"
    if [ "$INSTALL_DEV" == "1" ] && [ -f requirements-dev.txt ]; then
        while read -r line; do
            if [[ $line != *sys_platform* ]] || \
               [[ $line == *sys_platform*==*${PY_PLATFORM}* ]]; then
                name=$(echo "$line" | awk -F '[><=]+' '{ print $1 }')
                if [ "$name" == "cibuildwheel" ] && [ "$IS_UV" == "1" ]; then
                    uv tool install -p "$PY_VER_FOR_TOOLS" "$line"
                else
                    uv pip install --upgrade "$name"
                fi
            fi
        done < requirements-dev.txt
    fi

    # Install doc tools (sphinx and extensions)
    if [ "$INSTALL_DOC" == "1" ] && [ -f doc/requirements.txt ]; then
        uv tool install -p "$PY_VER_FOR_TOOLS" \
            --with-requirements=doc/requirements.txt sphinx
    fi
fi
popd >/dev/null || true
echo "::endgroup::"
