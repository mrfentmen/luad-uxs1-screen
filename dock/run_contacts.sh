#!/bin/bash
cd "$(dirname "$0")"
export MAMBA_ROOT_PREFIX=$PWD/mamba-root
exec ./bin/micromamba run -n ff python -u contacts.py > contacts.log 2>&1
