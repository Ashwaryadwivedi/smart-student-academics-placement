@echo off
rem Run from the Program folder: sets up a virtual environment, installs packages, seeds demo data and starts the portal.
cd /d "%~dp0..\Source_Code"
if not exist venv python -m venv venv
call venv\Scripts\activate
pip install -r requirements.txt
if not exist instance\smart_student.db python seed.py
python app.py
