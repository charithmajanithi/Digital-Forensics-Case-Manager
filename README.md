# Digital Forensics Case Manager

A local Streamlit application for organizing digital investigation cases, recording evidence metadata, checking file integrity with SHA-256, and documenting chain-of-custody events.

## Features

- Create investigation cases and save them in a local SQLite database.
- Record evidence filenames, file sizes, timestamps, and SHA-256 hashes.
- Re-upload a file and compare its hash with the recorded value.
- Record custody events, including the action, handler, date, and notes.
- Download a JSON report containing case, evidence, and custody details.

## Technology

- Python
- Streamlit
- SQLite
- SHA-256

## Run on Windows

Open PowerShell in the project folder and run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py