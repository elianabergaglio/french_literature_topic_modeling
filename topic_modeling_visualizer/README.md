# Topic Modeling Visualizer — Streamlit App

A Streamlit app for exploring BERTopic models trained on historical corpora. Supports dynamic topic visualization over time and downloading experiment data from Google Drive.

---

## Running locally (without Docker)

**Requirements:** Python 3.12, the `.venv` already set up.

```bash
cd topic_modeling_visualizer
source .venv/bin/activate
streamlit run app.py
```

The app looks for experiment data in `topic_modeling_visualizer/data/` by default.  
Override with the `DATA_DIR` environment variable:

```bash
DATA_DIR=/path/to/data streamlit run app.py
```

---

## Running with Docker

### Pull the image

```bash
docker pull leofaber/tm-app:latest
```

### Run

```bash
docker run -p 8501:8501 \
  -v /path/to/data:/data \
  -e DATA_DIR=/data \
  leofaber/tm-app:latest
```

On **Windows** (Docker Desktop):

```powershell
docker run -p 8501:8501 `
  -v C:\path\to\data:/data `
  -e DATA_DIR=/data `
  leofaber/tm-app:latest
```

Or configure volumes and environment variables through the Docker Desktop UI:

1. **Images** tab → find `leofaber/tm-app` → **Run** → expand **Optional settings**
2. Ports: host `8501` → container `8501`
3. Volumes: host path `C:\path\to\data` → container path `/data`
4. Environment variables: `DATA_DIR` = `/data`
5. Click **Run**

Open `http://localhost:8501` in a browser.

### Data folder layout

The app expects the following structure under `DATA_DIR`:

```
DATA_DIR/
└── {experiment_name}/
    └── {date}/
        ├── params.json
        ├── docs.pkl
        ├── data.pkl
        └── models/
            └── {configuration}/
                └── saved_model/
```

---

## Google Drive integration

The **Download Data** page lets you browse experiment folders stored on Google Drive at:

```
My Drive / topic_modeling_analysis / topic_modeling_output
```

### One-time setup

1. Go to [Google Cloud Console](https://console.cloud.google.com) → **APIs & Services** → **Credentials**
2. Create an **OAuth 2.0 Client ID** (type: *Desktop app*) and download it as `credentials.json`
3. Enable the **Google Drive API** for your project
4. Run the following once on a machine with a browser to generate `token.json`:

```bash
cd topic_modeling_visualizer
source .venv/bin/activate
CREDENTIALS_DIR=. python -c "from gdrive import get_drive_service; get_drive_service()"
```

A browser window opens for Google login. After approval, `token.json` is created in the current directory. The token refreshes automatically — you only need to do this once.

### Running with Drive support (Docker)

Create a local folder (e.g. `C:\dtm\credentials\`) and place both `credentials.json` and `token.json` inside it. Mount the folder as a volume:

```bash
# Linux
docker run -p 8501:8501 \
  -v /path/to/data:/data \
  -v /path/to/credentials:/credentials \
  -e DATA_DIR=/data \
  leofaber/tm-app:latest
```

```powershell
# Windows
docker run -p 8501:8501 `
  -v C:\path\to\data:/data `
  -v C:\dtm\credentials:/credentials `
  -e DATA_DIR=/data `
  leofaber/tm-app:latest
```

By default, the app looks for credentials at `/credentials/credentials.json` and `/credentials/token.json`.

| Variable | Default | Description |
|---|---|---|
| `CREDENTIALS_DIR` | `/credentials` | OAuth credential folder |
| `DRIVE_DATA_PATH` | `topic_modeling_analysis/topic_modeling_output` | Folder path in Google Drive |
| `DATA_DIR` | `data/` (next to `app.py`) | Local experiment data folder |

---

## Building the image

```bash
cd topic_modeling_visualizer
docker build -t leofaber/tm-app:latest .
docker push leofaber/tm-app:latest
```

The image is ~1.4 GB. It does **not** include torch or any embedding model — the BERTopic model uses pre-fitted topic assignments at runtime.
