import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from scipy.stats.mstats import gmean
from gensim.models import KeyedVectors
from typing import Iterable, List, Tuple

## Coherence 
def compute_coherence(embeddings: np.ndarray, use_geo_mean=True, std_penalty=0.2) -> float:
    """Returns mean pairwise cosine similarity."""
    sim_matrix = cosine_similarity(embeddings)
    # visualize_similarity_matrix(sim_matrix)
    n = len(embeddings)
    pairwise = sim_matrix[np.triu_indices(n, k=1)]
    if use_geo_mean:
        pairwise = np.clip(pairwise, 0.1, None)
        return float(gmean(pairwise))
    else:
        return float(np.mean(pairwise) - std_penalty*np.std(pairwise))


# def encode_all_words(topics_words: List[List[str]], model, model_cfg):
#     all_words = [w for topic in topics_words for w in topic]
#     encode_kwargs = {"normalize_embeddings": True}
#     if model_cfg["instruction"]:
#         encode_kwargs["prompt"] = model_cfg["instruction"]
#     return model.encode(all_words, batch_size=32, **encode_kwargs), all_words
def _is_double_word(word: str):
    return len(word.split(" ")) == 2

def _take_first(word: str):
    return word.split(" ")[0]

def _filter_words(topics_words: List[List[str]], model):
    filtered_topics = []
    skipped_words = []
    count_not_valid = {}
    for topic_words in topics_words:
        
        valid = [w for w in topic_words if w in model]
        skipped = [w for w in topic_words if w not in model]

        if len(skipped) not in count_not_valid:
            count_not_valid[len(skipped)] = 1
        else:
            count_not_valid[len(skipped)] += 1
            
        
        if len(valid) == 0 or len(valid) == 1:
            print(f"[WARNING] The number of valid words is: {len(valid)}. Skipped words: {skipped}.")

            valid = []
            skipped = []
            for w in topic_words:

                if _is_double_word(w):
                    w = _take_first(w)

                if w in model:
                    valid.append(w)
                else:
                    skipped.append(w)
            
            print(f"New valid words: {valid} New skipped words: {skipped}")

        skipped_words.append(skipped)
        filtered_topics.append(valid)

    print(f"[DEBUG] Number of topics: {len(topics_words)} Count: {count_not_valid}")
    return filtered_topics, skipped_words

def _encode(filtered_topics: List[List[str]], model):
    all_words = [w for topic in filtered_topics for w in topic]
    embeddings = np.array([model[w] for w in all_words])
    topic_sizes = [len(t) for t in filtered_topics]
    return embeddings, all_words, topic_sizes


# def encode_all_words_word2vec(topics_words: List[List[str]], model):
#     filtered_topics = []
#     skipped_words = []
    
#     for topic_words in topics_words:
        
#         valid_words = [w for w in topic_words if w in model]
#         skipped = [w for w in topic_words if w not in model]
#         if skipped:
#             skipped_words.append(skipped)
#         filtered_topics.append(valid_words)

#     print(f"Skipping words not in word2vec vocabulary: {skipped_words}")

#     return _encode(filtered_topics, model)


def encode_words_word2vec(
    topics_words: Iterable[Iterable[str]],
    model,
    verbose: bool = True,
) -> Tuple[np.ndarray, List[str], List[int]]:
    """
    Generic encoder for word2vec inputs.
    Accepts either:
      - List[List[str]] (multiple topics)
      - List[str] (single topic)
    """

    # Normalize input → always List of lists
    if isinstance(topics_words[0], str):  # single topic case
        topics_words = [topics_words]

    filtered_topics, skipped_words = _filter_words(topics_words, model)

    #if verbose and skipped_words:
    #    print(f"Skipping words not in word2vec vocabulary: {skipped_words}")

    return _encode(filtered_topics, model)


# def encode_topic_words_word2vec(topic_words: List[str], model):
#     filtered_topics = []
#     skipped_words = []

#     valid_words = [w for w in topic_words if w in model]
#     skipped = [w for w in topic_words if w not in model]
#     if skipped:
#         skipped_words.append(skipped)
#     filtered_topics.append(valid_words)
#     if skipped_words:
#         print(f"Skipping words not in word2vec vocabulary: {skipped_words}")

#     return _encode(filtered_topics, model)



def compute_centroids(embeddings, num_topics, num_topic_words):
    centroids = []
    idx = 0
    for i in range(num_topics):
        embs = embeddings[idx : idx + num_topic_words]
        idx += num_topic_words
        centroids.append(compute_centroid(embs))
    return centroids


def compute_topics_coherence(topic_ids, all_words, embeddings, num_topics, topic_sizes, use_geo_mean=True):
    # topic_sizes can be a List of per-topic word counts or a single int (uniform)
    if isinstance(topic_sizes, int):
        topic_sizes = [topic_sizes] * num_topics

    data = []
    idx = 0
    for i in range(num_topics):
        n = topic_sizes[i]
        topic_words = all_words[idx : idx + n]
        embs = embeddings[idx : idx + n]
        idx += n
        if n < 2:
            pairwise = -100
        else:
            pairwise = compute_coherence(embs, use_geo_mean)
        data.append({
            "topic": f'{topic_ids[i]}_' + '_'.join(topic_words),
            "coherence_pairwise": round(pairwise, 4),
        })
    return pd.DataFrame(data)


def compute_coherence_data_for_topic_model(model, topics_words, use_geo_mean=True, _encoded=None):
    num_topics = len(topics_words)
    topic_ids = range(num_topics)
    embeddings, all_words, topic_sizes = _encoded if _encoded is not None else encode_words_word2vec(topics_words, model)
    coherence_data = compute_topics_coherence(topic_ids, all_words, embeddings, num_topics, topic_sizes, use_geo_mean=use_geo_mean)
    return coherence_data


def compute_mean_coherence_for_topic_model(coherence_data, counts, threshold):
    mean_coherence = coherence_data["coherence_pairwise"].mean()
    num_below_threshold = sum([s<threshold for s in coherence_data['coherence_pairwise']])
    weighted_coherence = None
    geo_weighted_coherence = None

    if counts:
        weighted_coherence = np.average(coherence_data["coherence_pairwise"], weights=counts)
        geo_weighted_coherence = gmean(coherence_data["coherence_pairwise"], weights=counts)

    return {"mean_coherence": mean_coherence, "num_below_threshold":num_below_threshold, "weighted_coherence" : weighted_coherence, "geo_weighted_coherence" : geo_weighted_coherence}



# SIMILARITY


def compute_centroid(embeddings: np.ndarray) -> np.ndarray:
    """Returns the normalized centroid of a set of embeddings."""
    centroid = embeddings.mean(axis=0)
    centroid /= np.linalg.norm(centroid) + 1e-10
    return centroid

def compute_topic_similarity_mean(sim_matrix_concat, delta=0.2):
    lower_triangle_indices = np.tril_indices(sim_matrix_concat.shape[0], k=-1)
    lower_triangle_mean = sim_matrix_concat[lower_triangle_indices].mean()
    lower_triangle_std = sim_matrix_concat[lower_triangle_indices].std()
    return lower_triangle_mean - delta*lower_triangle_std


def compute_topic_redundancy_percentage(sim_matrix_concat, threshold=0.7):
    lower_triangle_indices = np.tril_indices(sim_matrix_concat.shape[0], k=-1)
    num_of_similar_topics = len([v for v in sim_matrix_concat[lower_triangle_indices] if v > threshold])
    number_of_cells_under_diagonal = int((sim_matrix_concat.shape[0]*sim_matrix_concat.shape[0] - sim_matrix_concat.shape[0]) / 2)
    num_of_similar_topics_perc = num_of_similar_topics / number_of_cells_under_diagonal*100
    return num_of_similar_topics_perc


## MAIN API
def compute_coherence_for_topic_model(model, topics_words, counts, use_geo_mean=True, threshold=0.4, _encoded=None):
    coherence_data = compute_coherence_data_for_topic_model(model, topics_words, use_geo_mean=use_geo_mean, _encoded=_encoded)
    return compute_mean_coherence_for_topic_model(coherence_data, counts, threshold)

def compute_redundancy_for_topic_model(topics_words, word2vec_model, delta=0.2, threshold=0.7, _encoded=None):
    embeddings, all_words, topic_sizes = _encoded if _encoded is not None else encode_words_word2vec(topics_words, word2vec_model)

    centroids = []
    idx = 0
    for n in topic_sizes:
        centroids.append(compute_centroid(embeddings[idx:idx + n]))
        idx += n

    sim_matrix = cosine_similarity(centroids, centroids)
    mean_similarity = compute_topic_similarity_mean(sim_matrix, delta=delta)
    redundancy_percentage = compute_topic_redundancy_percentage(sim_matrix, threshold=threshold)
    return {"mean_similarity": mean_similarity, "redundancy_percentage": redundancy_percentage}

def compute_all_metrics_for_topic_model(model, topics_words, counts, use_geo_mean=True, coherence_threshold=0.4, redundancy_delta=0.2, redundancy_threshold=0.7):
    encoded = encode_words_word2vec(topics_words, model)
    coherence_results = compute_coherence_for_topic_model(model, topics_words, counts, use_geo_mean, coherence_threshold, _encoded=encoded)
    redundancy_results = compute_redundancy_for_topic_model(topics_words, model, redundancy_delta, redundancy_threshold, _encoded=encoded)
    return coherence_results, redundancy_results