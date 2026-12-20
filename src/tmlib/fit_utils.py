import os 
import json
import numpy as np

def create_or_load_embeddings(docs, embedding_model, embeddings_file):
    if os.path.exists(embeddings_file):
        print(f"Loading embeddings from disk: {embeddings_file}")
        embeddings = np.load(embeddings_file)
    else:
        print("Computing embeddings...")
        embeddings = embedding_model.encode(docs, show_progress_bar=True)
        np.save(embeddings_file, embeddings)
        print(f"Embeddings saved to {embeddings_file}")
    return embeddings


def save_parameters(output_dir, **params):
    """
    Save experiment parameters to a JSON file.
    
    Args:
        output_dir: Directory to save the parameters file
        **params: Arbitrary keyword arguments containing all parameters
    """
    # Convert Path objects to strings for JSON serialization
    serializable_params = {
        key: str(value) if hasattr(value, '__fspath__') else value 
        for key, value in params.items()
    }
    
    with open(output_dir / "params.json", "w") as outfile:
        json.dump(serializable_params, outfile, indent=4)