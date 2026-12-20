"""Business logic for the dynamic topic modeling app."""

import hashlib
import json
import os
import pickle
from pathlib import Path

import pandas as pd
from bertopic import BERTopic

from lib import fill_missing_timestamps, get_decade_midpoint_year

BASE_DIR = Path(os.environ["DATA_DIR"]) if "DATA_DIR" in os.environ else Path(__file__).parent / "data"
CACHE_DIR = BASE_DIR / ".cache"


# ── Filesystem helpers ─────────────────────────────────────────────────────────

def list_experiment_names(base_dir: Path) -> list[str]:
    """Return top-level experiment name folders."""
    if not base_dir.exists():
        return []
    return sorted(d.name for d in base_dir.iterdir() if d.is_dir() and not d.name.startswith("."))


def list_dates(experiment_name_dir: Path) -> list[str]:
    """Return date folders that contain params.json and at least one model configuration."""
    return sorted(
        d.name
        for d in experiment_name_dir.iterdir()
        if d.is_dir()
        and (d / "params.json").exists()
        and (d / "models").is_dir()
        and any((c / "saved_model").is_dir() for c in (d / "models").iterdir() if c.is_dir())
    )


def list_model_configs(experiment_dir: Path) -> list[str]:
    models_dir = experiment_dir / "models"
    if not models_dir.is_dir():
        return []
    return sorted(d.name for d in models_dir.iterdir() if d.is_dir() and (d / "saved_model").is_dir())


# ── Data / model loading ───────────────────────────────────────────────────────

def load_experiment_data(experiment_dir: Path) -> tuple:
    """Return (params, docs, data) from an experiment folder."""
    with open(experiment_dir / "params.json") as f:
        params = json.load(f)
    with open(experiment_dir / "docs.pkl", "rb") as f:
        docs = pickle.load(f)
    with open(experiment_dir / "data.pkl", "rb") as f:
        data = pickle.load(f)
    return params, docs, data


def load_model(experiment_dir: Path, conf: str) -> BERTopic:
    model_path = experiment_dir / "models" / conf / "saved_model"
    return BERTopic.load(model_path, embedding_model=None)


def prepare_timestamps(data: pd.DataFrame) -> list[str]:
    data = data.copy()
    data["mid_decade_year"] = data["year"].apply(get_decade_midpoint_year)
    data["timestamp"] = data["mid_decade_year"].apply(
        lambda y: f"{int(y)}-01-01 00:00:00" if y is not None else None
    )
    return data["timestamp"].tolist()


# ── Topics-over-time computation with disk cache ───────────────────────────────

def _cache_key(experiment_dir: Path, conf: str, evolution_tuning: bool, global_tuning: bool) -> str:
    raw = f"{experiment_dir}|{conf}|{evolution_tuning}|{global_tuning}"
    return hashlib.md5(raw.encode()).hexdigest()


def _cache_path(key: str) -> Path:
    CACHE_DIR.mkdir(exist_ok=True)
    return CACHE_DIR / f"{key}.pkl"


def compute_topics_over_time(
    topic_model: BERTopic,
    docs: list,
    timestamps: list,
    experiment_dir: Path,
    conf: str,
    evolution_tuning: bool,
    global_tuning: bool,
) -> tuple[pd.DataFrame, bool]:
    """Return (topics_over_time DataFrame, from_cache: bool)."""
    key = _cache_key(experiment_dir, conf, evolution_tuning, global_tuning)
    path = _cache_path(key)

    if path.exists():
        with open(path, "rb") as f:
            return pickle.load(f), True

    tot = topic_model.topics_over_time(
        docs, timestamps,
        nr_bins=None,
        evolution_tuning=evolution_tuning,
        global_tuning=global_tuning,
    )
    with open(path, "wb") as f:
        pickle.dump(tot, f)
    return tot, False


# ── Per-topic tables with all Words variants ───────────────────────────────────

def _prepare_topic_df(tot: pd.DataFrame, topic_id: int) -> pd.DataFrame:
    """Fill missing timestamps for one topic and return indexed by Timestamp."""
    df = fill_missing_timestamps(tot[tot["Topic"] == topic_id].copy())
    df["Year"] = df["Timestamp"].apply(
        lambda t: t.year if hasattr(t, "year") else int(str(t)[:4])
    )
    return df.set_index("Timestamp")


def build_per_topic_tables(
    tot_std: pd.DataFrame,
    tot_evo: pd.DataFrame,
    tot_glob: pd.DataFrame,
    tot_evo_glob: pd.DataFrame,
    selected_topic_ids: list[int],
) -> dict:
    """
    For each selected topic return a DataFrame with columns:
    Year, Topic, Frequency, Words, Words (evo), Words (glob), Words (evo+glob)
    aligned by Timestamp.
    """
    result = {}
    for topic_id in selected_topic_ids:
        base = _prepare_topic_df(tot_std, topic_id)
        merged = (
            base[["Year", "Topic", "Frequency", "Words"]]
            .join(
                _prepare_topic_df(tot_evo,      topic_id)[["Words"]].rename(columns={"Words": "Words (evo)"}),
            )
            .join(
                _prepare_topic_df(tot_glob,     topic_id)[["Words"]].rename(columns={"Words": "Words (glob)"}),
            )
            .join(
                _prepare_topic_df(tot_evo_glob, topic_id)[["Words"]].rename(columns={"Words": "Words (evo+glob)"}),
            )
        )
        result[topic_id] = merged.reset_index(drop=True)
    return result


# ── Visualization ──────────────────────────────────────────────────────────────

def build_visualization(
    topic_model: BERTopic,
    topics_over_time: pd.DataFrame,
    selected_topic_ids: list[int],
    normalize_frequency: bool,
    width: int = 1200,
) -> tuple:
    """Return (plotly Figure, {topic_id: DataFrame}) for the selected topics."""
    filtered = fill_missing_timestamps(
        topics_over_time[topics_over_time["Topic"].isin(selected_topic_ids)]
    )
    fig = topic_model.visualize_topics_over_time(
        filtered,
        topics=selected_topic_ids,
        normalize_frequency=normalize_frequency,
        width=width,
    )
    per_topic = {
        topic_id: filtered[filtered["Topic"] == topic_id].reset_index(drop=True)
        for topic_id in selected_topic_ids
    }
    return fig, per_topic
