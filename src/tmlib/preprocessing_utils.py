import re, glob, os
from pathlib import Path
from typing import Tuple


def extract_metadata_from_filename(filename: str) -> Tuple[str, int]:
    """
    Extract work name and year from filename.
    
    Expected format: Author_WorkName_Year_type.txt
    e.g., "Havet_Mireille_Carnaval_1922_cleaned.txt"
    
    Args:
        filename: The filename to parse
        
    Returns:
        Tuple of (work_name, year)
    """
    # Remove file extension
    name_without_ext = os.path.splitext(filename)[0]
    
    # Split by underscores
    parts = name_without_ext.split('_')
    
    if len(parts) >= 4:
        # Try to find year (4-digit number)
        year = None
        for i, part in enumerate(parts):
            if re.match(r'^\d{4}$', part):
                year = int(part)
                # Work name is everything between author and year
                if i >= 2:
                    work_name = '_'.join(parts[1:i])
                else:
                    work_name = parts[1] if len(parts) > 1 else "Unknown"
                break
        
        if year is None:
            # Fallback: assume last numeric part is year
            for part in reversed(parts):
                if part.isdigit():
                    year = int(part)
                    break
            work_name = '_'.join(parts[1:-1]) if len(parts) > 2 else "Unknown"
            
    else:
        # Fallback for non-standard filenames
        work_name = name_without_ext
        year = None
        
    if year is None:
        raise Exception(f"Year is None for work: {filename}")
    
    return work_name or "Unknown", year or 0

def spacy_tagging(text: str, nlp, max_length=1000000):
    """Tokenize/tag text with spaCy.

    Splits the text into as many chunks as needed so that every chunk stays
    under ``max_length`` characters (spaCy raises above ~1,000,000). Chunks are
    cut on whitespace where possible to avoid splitting a token in two.

    Returns a list of spaCy ``Doc`` objects (one per chunk).
    """
    if len(text) <= max_length:
        return [nlp(text)]

    print("Splitting text..")
    chunks = []
    start, n = 0, len(text)
    while start < n:
        end = min(start + max_length, n)
        if end < n:
            # Back up to the last whitespace to avoid splitting a token
            split = text.rfind(" ", start, end)
            if split > start:
                end = split
        chunks.append(text[start:end])
        start = end
    return [nlp(chunk) for chunk in chunks]

def find_decade_folders(root_data_dir):
    return [d for d in glob.glob(os.path.join(root_data_dir, "*")) 
                    if os.path.isdir(d) and os.path.basename(d).replace('-', '').isdigit()]

def get_all_work_from_decade_folder(decade_path, subdir):
    decade_path = Path(decade_path)
    raw_path = decade_path / subdir
    if not raw_path.exists():
        print(f"Warning: {raw_path} does not exist")
        return []
    txt_files = glob.glob(os.path.join(raw_path, "*.txt"))
    return [(txt_file,decade_path.name) for txt_file in txt_files]


def load_spacy_model(require_gpu=True, spacy_model = "fr_dep_news_trf"):
    import torch
    import spacy

    if require_gpu:
        spacy.require_gpu()

    # Only load tagger component, disable others to save memory
    # We only need POS tagging, not NER, parser, etc.
    nlp = spacy.load(spacy_model, disable=["ner", "lemmatizer"])

    # Set smaller batch size to reduce memory usage
    # nlp.batch_size = 50

    print(f"Loaded spaCy model with components: {nlp.pipe_names}")
    return nlp
