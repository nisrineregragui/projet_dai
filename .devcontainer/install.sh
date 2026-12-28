set -eu
cd "$(dirname "$0")/../Projet"
sudo apt-get update -qq
sudo apt-get install -y libgomp1
python -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m pytest -q
umask 077
.venv/bin/python start.py --init
