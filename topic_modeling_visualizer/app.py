"""Streamlit front-end for dynamic topic modeling exploration."""

import io
from pathlib import Path

import pandas as pd
import streamlit as st

from lib import get_decade_midpoint_year
from gdrive import (
    get_drive_service,
    list_drive_experiments,
    list_drive_subfolders,
    get_drive_file_id,
    read_drive_json,
    download_drive_file,
    download_drive_folder,
    _find_folder_id,
)
from core import (
    BASE_DIR,
    build_per_topic_tables,
    build_visualization,
    compute_topics_over_time,
    list_experiment_names,
    list_dates,
    list_model_configs,
    load_experiment_data,
    load_model,
    prepare_timestamps,
)

st.set_page_config(layout="wide", page_title="Topic Modeling Visualizer")
st.title("Topic Modeling Visualizer")

page = st.sidebar.radio("Navigation", ["Analysis", "Download Data"], label_visibility="collapsed")

# ══════════════════════════════════════════════════════════════════════════════
# Download Data page
# ══════════════════════════════════════════════════════════════════════════════

if page == "Download Data":
    st.header("Download Data from Google Drive")

    if st.button("Connect / Refresh", type="primary"):
        for key in ("drive_service", "drive_experiments", "_dl_exp_id",
                    "dl_timestamps", "_dl_ts_id", "dl_params"):
            st.session_state.pop(key, None)
        st.rerun()

    # ── Connect ───────────────────────────────────────────────────────────────
    if "drive_service" not in st.session_state:
        with st.spinner("Connecting to Google Drive…"):
            try:
                _svc = get_drive_service()
                _exps = list_drive_experiments(_svc)
                st.session_state["drive_service"] = _svc
                st.session_state["drive_experiments"] = _exps
            except FileNotFoundError as e:
                st.error(str(e))
                st.stop()
            except Exception as e:
                st.error(f"Failed to connect to Google Drive: {e}")
                st.stop()

    _service = st.session_state["drive_service"]
    _experiments = st.session_state["drive_experiments"]

    if not _experiments:
        st.info("No experiment folders found in the Drive data folder.")
        st.stop()

    # ── Step 1: Select experiment ─────────────────────────────────────────────
    _exp_names = [e["name"] for e in _experiments]
    _sel_exp_name = st.selectbox("1. Experiment", _exp_names)
    _sel_exp = next(e for e in _experiments if e["name"] == _sel_exp_name)

    if st.session_state.get("_dl_exp_id") != _sel_exp["id"]:
        for key in ("dl_timestamps", "_dl_ts_id", "dl_params"):
            st.session_state.pop(key, None)
        st.session_state["_dl_exp_id"] = _sel_exp["id"]

    # ── Step 2: Select timestamp ──────────────────────────────────────────────
    if "dl_timestamps" not in st.session_state:
        with st.spinner("Loading timestamp folders…"):
            st.session_state["dl_timestamps"] = list_drive_subfolders(_service, _sel_exp["id"])

    _timestamps = st.session_state["dl_timestamps"]
    if not _timestamps:
        st.warning("No timestamp folders found inside the selected experiment.")
        st.stop()

    if len(_timestamps) == 1:
        _sel_ts = _timestamps[0]
        st.caption(f"2. Timestamp: **{_sel_ts['name']}** (auto-selected)")
    else:
        _ts_names = [t["name"] for t in _timestamps]
        _sel_ts_name = st.selectbox("2. Timestamp", _ts_names)
        _sel_ts = next(t for t in _timestamps if t["name"] == _sel_ts_name)

    if st.session_state.get("_dl_ts_id") != _sel_ts["id"]:
        st.session_state.pop("dl_params", None)
        st.session_state["_dl_ts_id"] = _sel_ts["id"]

    # ── Step 3: Read params.json ──────────────────────────────────────────────
    if "dl_params" not in st.session_state:
        with st.spinner("Reading params.json…"):
            try:
                st.session_state["dl_params"] = read_drive_json(
                    _service, _sel_ts["id"], "params.json"
                )
            except FileNotFoundError as e:
                st.error(str(e))
                st.stop()

    _params = st.session_state["dl_params"]

    # ── Step 4: Select configuration ──────────────────────────────────────────
    st.subheader("3. Select configuration")

    def _pick(label: str, key: str, raw):
        vals = raw if isinstance(raw, list) else [raw]
        if len(vals) == 1:
            st.caption(f"{label}: **{vals[0]}** (auto-selected)")
            return vals[0]
        return st.selectbox(label, vals, key=key)

    _sel_emb  = _pick("Embedding model",  "dl_emb", _params.get("embedding_model_name", []))
    _sel_nn   = _pick("n_neighbors",      "dl_nn",  _params.get("n_neighbors", []))
    _sel_nc   = _pick("n_components",     "dl_nc",  _params.get("n_components", []))
    _sel_mc   = _pick("min_cluster_size", "dl_mc",  _params.get("min_cluster_size", []))
    _sel_iter = st.selectbox("Iteration (id)", list(range(11)), key="dl_iter")

    _config_name = (
        f"n_neighbors_{_sel_nn}"
        f"_n_components_{_sel_nc}"
        f"_min_cluster_size_{_sel_mc}"
        f"_embed_{_sel_emb}"
        f"_iter_{_sel_iter}"
    )
    st.caption(f"Config folder: `{_config_name}`")

    _dest_base = BASE_DIR / _sel_exp_name / _sel_ts["name"]
    st.markdown(f"**Local destination:** `{_dest_base}`")

    # ── Step 5 & 6: Download ──────────────────────────────────────────────────
    if st.button("Download", type="primary"):
        _status = st.empty()

        _status.info("Locating 'models' folder on Drive…")
        _models_folder_id = _find_folder_id(_service, "models", _sel_ts["id"])
        if _models_folder_id is None:
            st.error("'models' folder not found in the timestamp directory on Drive.")
            st.stop()

        _config_folder_id = _find_folder_id(_service, _config_name, _models_folder_id)
        if _config_folder_id is None:
            st.error(f"Config folder `{_config_name}` not found inside 'models' on Drive.")
            st.stop()

        _dest_model_dir = _dest_base / "models" / _config_name
        _status.info(f"Downloading model folder…")
        download_drive_folder(_service, _config_folder_id, _dest_model_dir)
        st.success(f"Model downloaded → `{_dest_model_dir}`")

        for _fname in ["data.pkl", "docs.pkl", "timestamps.pkl", "params.json"]:
            _status.info(f"Downloading {_fname}…")
            _fid = get_drive_file_id(_service, _sel_ts["id"], _fname)
            if _fid is None:
                st.warning(f"'{_fname}' not found on Drive — skipping.")
                continue
            download_drive_file(_service, _fid, _dest_base / _fname)
        _status.empty()
        st.success(f"Data files downloaded → `{_dest_base}`")

    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
# Analysis page
# ══════════════════════════════════════════════════════════════════════════════

# ── 1. Model selection ────────────────────────────────────────────────────────

experiment_names = list_experiment_names(BASE_DIR)
if not experiment_names:
    st.error("No experiment folders found. Check your DATA_DIR.")
    st.stop()

with st.expander("Load Model", expanded=True):
    col1, col2, col3 = st.columns(3)
    selected_experiment = col1.selectbox("Experiment", experiment_names)

    dates = list_dates(BASE_DIR / selected_experiment)
    selected_date = col2.selectbox("Date", dates) if dates else None

    if not selected_date:
        st.warning("No valid runs found for this experiment.")
        st.stop()

    experiment_dir = BASE_DIR / selected_experiment / selected_date
    model_configs = list_model_configs(experiment_dir)

    if not model_configs:
        st.warning("No model configurations found.")
        st.stop()

    selected_conf = col3.selectbox("Configuration", model_configs)

    load_clicked = st.button("Load data", type="primary")


@st.cache_resource
def _load_model_and_data(experiment: str, date: str, conf: str):
    exp_dir = Path(BASE_DIR) / experiment / date
    _, docs, data = load_experiment_data(exp_dir)
    model = load_model(exp_dir, conf)
    timestamps = prepare_timestamps(data)
    return model, docs, timestamps, data


if load_clicked:
    for key in ("_computed_for", "topic_df", "topic_editor", "doc_info", "_doc_info_for",
                "viz_fig", "viz_per_topic", "chunks_result", "topic_model"):
        st.session_state.pop(key, None)

if "topic_model" not in st.session_state and not load_clicked:
    st.info("Select an experiment and press **Load data** to begin.")
    st.stop()

if "topic_model" not in st.session_state:
    with st.spinner("Loading model…"):
        topic_model, docs, timestamps, data = _load_model_and_data(selected_experiment, selected_date, selected_conf)
    st.session_state["topic_model"] = topic_model
    st.session_state["docs"] = docs
    st.session_state["timestamps"] = timestamps
    st.session_state["data"] = data
    st.session_state["experiment_dir"] = str(experiment_dir)
    st.session_state["selected_conf"] = selected_conf
else:
    topic_model = st.session_state["topic_model"]
    docs = st.session_state["docs"]
    timestamps = st.session_state["timestamps"]
    data = st.session_state["data"]
    experiment_dir = Path(st.session_state["experiment_dir"])
    selected_conf = st.session_state["selected_conf"]

# Auto-compute all 4 tuning variants; rerun only when the model selection changes.
_model_key = (selected_experiment, selected_date, selected_conf)
if st.session_state.get("_computed_for") != _model_key:
    with st.spinner("Computing topics over time for all tuning variants… (cached to disk)"):
        tot_std,      _ = compute_topics_over_time(topic_model, docs, timestamps, experiment_dir, selected_conf, False, False)
        tot_evo,      _ = compute_topics_over_time(topic_model, docs, timestamps, experiment_dir, selected_conf, True,  False)
        tot_glob,     _ = compute_topics_over_time(topic_model, docs, timestamps, experiment_dir, selected_conf, False, True)
        tot_evo_glob, _ = compute_topics_over_time(topic_model, docs, timestamps, experiment_dir, selected_conf, True,  True)
    st.session_state["tot_std"]      = tot_std
    st.session_state["tot_evo"]      = tot_evo
    st.session_state["tot_glob"]     = tot_glob
    st.session_state["tot_evo_glob"] = tot_evo_glob
    st.session_state["topics_over_time"] = tot_std
    st.session_state["_computed_for"] = _model_key
    st.session_state.pop("topic_df", None)
    st.session_state.pop("topic_editor", None)


with st.expander("Check Topics", expanded=True):
    topic_info = topic_model.get_topic_info()
    topic_info = topic_info[topic_info["Topic"] != -1].reset_index(drop=True)

    # Build the base DataFrame once (never mutated — data_editor tracks diffs via key).
    if "topic_df" not in st.session_state:
        df = topic_info[["Topic", "Count"]].rename(columns={"Count": "Frequency"}).copy()
        df["Top Words"] = df["Topic"].apply(
            lambda tid: ", ".join(w for w, _ in topic_model.get_topic(tid)[:10])
        )
        df["Selected"] = False
        st.session_state["topic_df"] = df

    edited = st.data_editor(
        st.session_state["topic_df"],
        column_config={
            "Topic":     st.column_config.NumberColumn("ID",        disabled=True, width="small"),
            "Top Words": st.column_config.TextColumn("Top Words",   disabled=True),
            "Frequency": st.column_config.NumberColumn("Frequency", disabled=True),
            "Selected":  st.column_config.CheckboxColumn("Select"),
        },
        width='stretch',
        hide_index=True,
        key="topic_editor",
    )

    selected_topic_ids: list[int] = edited[edited["Selected"]]["Topic"].tolist()
    st.caption(f"Selected topics: {selected_topic_ids if selected_topic_ids else 'none'}")


# ── 3. Dynamic topic modeling ─────────────────────────────────────────────────

with st.expander("Dynamic topic modeling", expanded=True):
    normalize_frequency = st.checkbox("Normalize frequency", value=False)

    if st.button("Dynamic topic modeling"):
        if not selected_topic_ids:
            st.warning("Select at least one topic in the table above.")
        else:
            with st.spinner("Building visualization…"):
                fig, _ = build_visualization(
                    topic_model,
                    st.session_state["topics_over_time"],
                    selected_topic_ids,
                    normalize_frequency,
                )
                per_topic = build_per_topic_tables(
                    st.session_state["tot_std"],
                    st.session_state["tot_evo"],
                    st.session_state["tot_glob"],
                    st.session_state["tot_evo_glob"],
                    selected_topic_ids,
                )
            st.session_state["viz_fig"] = fig
            st.session_state["viz_per_topic"] = per_topic

    if "viz_fig" in st.session_state:
        st.plotly_chart(st.session_state["viz_fig"], width='stretch')

        for topic_id, df in st.session_state["viz_per_topic"].items():
            topic_name = st.session_state["topic_df"].loc[
                st.session_state["topic_df"]["Topic"] == topic_id, "Top Words"
            ].iloc[0]
            st.subheader(f"Topic {topic_id} — {topic_name}")
            st.dataframe(
                df,
                width='stretch',
                hide_index=True,
                column_config={"Topic": st.column_config.NumberColumn("ID", width="small")},
            )

        _dtm_combined = pd.concat(
            [
                df[["Year", "Topic", "Frequency", "Words"]].rename(columns={"Topic": "ID"})
                for df in st.session_state["viz_per_topic"].values()
            ],
            ignore_index=True,
        )
        _dtm_topics_part = "-".join(str(t) for t in st.session_state["viz_per_topic"].keys())
        _dtm_filename = f"{selected_experiment}_dynamic_topics_{_dtm_topics_part}.csv"
        _dtm_col_csv, _dtm_col_xls = st.columns(2)
        _dtm_col_csv.download_button(
            label="Download CSV",
            data=_dtm_combined.to_csv(index=False).encode("utf-8"),
            file_name=_dtm_filename,
            mime="text/csv",
        )
        _dtm_xls_buf = io.BytesIO()
        _dtm_combined.to_excel(_dtm_xls_buf, index=False, engine="openpyxl")
        _dtm_col_xls.download_button(
            label="Download Excel",
            data=_dtm_xls_buf.getvalue(),
            file_name=_dtm_filename.replace(".csv", ".xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )


# ── 4. Close reading ──────────────────────────────────────────────────────────

with st.expander("Close reading", expanded=True):
    # Cache doc_info (expensive) per model selection.
    if st.session_state.get("_doc_info_for") != _model_key:
        with st.spinner("Loading document info…"):
            doc_info = topic_model.get_document_info(docs=docs, df=data)
            doc_info["Decade"] = doc_info["year"].apply(
                lambda y: get_decade_midpoint_year(y) if 1920 <= y <= 2020 else None
            )
        st.session_state["doc_info"] = doc_info
        st.session_state["_doc_info_for"] = _model_key

    doc_info = st.session_state["doc_info"]

    available_decades = sorted(doc_info["Decade"].dropna().unique().astype(int).tolist())
    available_topic_ids = sorted(doc_info.loc[doc_info["Topic"] != -1, "Topic"].unique().astype(int).tolist())

    col1, col2 = st.columns(2)
    selected_decades = col1.multiselect(
        "Decades",
        options=available_decades,
        format_func=lambda y: f"{y - 5}s",
    )
    selected_chunk_topics = col2.multiselect(
        "Topic IDs",
        options=available_topic_ids,
    )

    if st.button("Search chunks"):
        if not selected_decades or not selected_chunk_topics:
            st.warning("Select at least one decade and one topic.")
        else:
            mask = doc_info["Decade"].isin(selected_decades) & doc_info["Topic"].isin(selected_chunk_topics)
            result = doc_info.loc[mask, ["chunk_id", "chunk_text", "work_name", "year", "Topic"]].reset_index(drop=True)
            top_words = {
                tid: ", ".join(w for w, _ in topic_model.get_topic(tid)[:10])
                for tid in result["Topic"].unique()
            }
            result["top_words"] = result["Topic"].map(top_words)
            st.session_state["chunks_result"] = result

    if "chunks_result" in st.session_state:
        st.dataframe(
            st.session_state["chunks_result"],
            use_container_width=True,
            hide_index=True,
            column_config={
                "chunk_id":   st.column_config.TextColumn("Chunk ID"),
                "chunk_text": st.column_config.TextColumn("Text"),
                "work_name":  st.column_config.TextColumn("Work"),
                "year":       st.column_config.NumberColumn("Year", format="%d"),
                "Topic":      st.column_config.NumberColumn("Topic ID", width="small"),
                "top_words":  st.column_config.TextColumn("Top Words"),
            },
        )
        _decades_part = "all_decades" if set(selected_decades) == set(available_decades) else "-".join(str(d) for d in sorted(selected_decades))
        _topics_part  = "all_topics"  if set(selected_chunk_topics) == set(available_topic_ids) else "-".join(str(t) for t in sorted(selected_chunk_topics))
        _dl_filename  = f"{selected_experiment}_decades_{_decades_part}_topics_{_topics_part}.csv"
        _col_csv, _col_xls = st.columns(2)
        _col_csv.download_button(
            label="Download CSV",
            data=st.session_state["chunks_result"].to_csv(index=False).encode("utf-8"),
            file_name=_dl_filename,
            mime="text/csv",
        )
        _xls_buf = io.BytesIO()
        st.session_state["chunks_result"].to_excel(_xls_buf, index=False, engine="openpyxl")
        _col_xls.download_button(
            label="Download Excel",
            data=_xls_buf.getvalue(),
            file_name=_dl_filename.replace(".csv", ".xlsx"),
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
