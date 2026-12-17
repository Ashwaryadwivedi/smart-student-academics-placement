#!/usr/bin/env bash
# Run from anywhere: sets up a virtual environment, installs packages, seeds demo data and starts the portal.
cd "$(dirname "$0")/../Source_Code" || exit 1
[ -d venv ] || python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
[ -f instance/smart_student.db ] || python seed.py
python app.py
