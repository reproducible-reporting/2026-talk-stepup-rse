#!/usr/bin/env bash
# SPDX-FileCopyrightText: 2026 StepUp Talk AUTHORS (https://github.com/reproducible-reporting/2026-talk-stepup-rse)
# SPDX-License-Identifier: CC-BY-4.0

# Settings
PYTHON_VERSION=3.14

# Bootstrap uv
mkdir -p .venv/bin/
curl -LsSf https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL=".venv/bin" sh

# Install venv in the same .venv directory
export UV_PYTHON_INSTALL_DIR=.venv/uv-python
.venv/bin/uv venv --allow-existing --python=$PYTHON_VERSION --managed-python

# Install dependencies
.venv/bin/uv sync

# Install prek as a pre-commit hook
.venv/bin/uv run prek install

# Create the shell.sh script
cat > shell.sh << EOF
#!/usr/bin/env bash
export PROJECT_ROOT=$PWD
export UGENTISH="\${PROJECT_ROOT}/ugentish"

# StepUp
export STEPUP_PATH_FILTER="+\${UGENTISH}/"

# Typst
export TYPST_PACKAGE_PATH="\${UGENTISH}/typst/packages"

# Python
export PYTHONNOUSERSITE=1
source .venv/bin/activate
export MATPLOTLIBRC="\${UGENTISH}/matplotlib/matplotlibrc"


$SHELL -i
EOF

# Derive an .envrc file from the subshell script.
head -n-1 shell.sh | tail -n+2 > .envrc
chmod +x shell.sh

# Clone the ugentish repo
[ -d ugentish ] || git clone git@github.com:reproducible-reporting/ugentish.git
