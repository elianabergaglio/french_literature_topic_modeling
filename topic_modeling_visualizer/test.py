from pathlib import Path
import json
import pickle

from bertopic import BERTopic

import argparse
parser = argparse.ArgumentParser()
parser.add_argument("output_dir", type=Path)
args = parser.parse_args()
output_dir = args.output_dir
with open(output_dir / "params.json", 'r') as f:
    params = json.load(f)
with open(output_dir / "docs.pkl", "rb") as f:
    docs = pickle.load(f)
with open(output_dir / "data.pkl", "rb") as f:
    data = pickle.load(f)


# data_root = Path(base_dir) / "topic_modeling_data"

conf = "n_neighbors_10_n_components_5_min_cluster_size_30_embed_paraphrase-multilingual-MiniLM-L12-v2_iter_0"

topic_model = BERTopic.load(output_dir / "models" / conf / "saved_model", embedding_model=params["embedding_model_name"])

from lib import get_decade_midpoint_year, fill_missing_timestamps

data['mid_decade_year'] = data['year'].apply(get_decade_midpoint_year)
data['timestamp'] = data['mid_decade_year'].apply(lambda y: f"{int(y)}-01-01 00:00:00" if y is not None else None)
timestamps = data["timestamp"].tolist()

topics_over_time = topic_model.topics_over_time(docs, timestamps, nr_bins=None, evolution_tuning=False, global_tuning=False)
#breakpoint()
topics_over_time = fill_missing_timestamps(
    topics_over_time[
        (topics_over_time["Topic"]==0) |
        (topics_over_time["Topic"]==62) | 
        (topics_over_time["Topic"]==107) |
        (topics_over_time["Topic"]==129) 

    ]
)

fig = topic_model.visualize_topics_over_time(topics_over_time, topics=[62, 107], normalize_frequency=False, width=1200)
fig.show()