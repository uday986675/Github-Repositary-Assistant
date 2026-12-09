# GitHub Repository Assistant

An AI-powered assistant that clones a GitHub repository, indexes its files, and answers questions about the code using retrieval-augmented generation.

## Requirements

- Python 3.10 (the version used for development)
- Git installed and available on `PATH`
- Google AI API key and Groq API key

## Setup on Windows

Run these commands from the repository root in PowerShell:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Open `.env` and set:

```dotenv
GOOGLE_API_KEY=your_google_api_key
GROQ_API_KEY=your_groq_api_key
```

Keep `.env` private; it is excluded from Git.

## Run the app

```powershell
streamlit run responder.py
```

Enter a GitHub repository URL in the sidebar and choose **Process Repository**. The first run may take longer while the embedding model is downloaded and the repository is indexed. Git must be installed for cloning.

Each Streamlit session stores its clone and vector index in a separate workspace. Ingestion skips common generated/build files and credential-like files, limits individual files to 1 MB, and limits total input to 100 MB per repository.

Assistant answers stream into the chat as they are generated. Exact file-content requests are displayed as code after the file is read.

## Run tests

```powershell
python -m pytest
```

Pytest discovers the isolated tests in `tests/`; cloning and model calls are mocked, so the suite does not require network access or API keys.

## Dependencies

`requirements.txt` lists the application's direct dependencies and pytest, rather than a full environment freeze. Most package versions are pinned to the versions used during development; `pypdf` is included for PDF ingestion.
