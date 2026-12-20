#!/usr/bin/env python3
"""
Text preprocessing script for topic modeling.
Contains functions for each recommended preprocessing operation.
"""
import os, shutil, glob, argparse
from pathlib import Path
import gc

import torch # keep this before spacy
import spacy
from tqdm import tqdm

from tmlib.preprocessing_utils import (
    get_all_work_from_decade_folder, 
    load_spacy_model, 
    find_decade_folders
)

from tmlib.preprocessing import (
    filter_proper_nouns,
    #normalize_breakline,
    normalize_punctuation,
    preprocess_french_pdf_for_bertopic,
    #normalize_whitespace
)

def preprocess_text(nlp, text: str) -> str:
    """
    Apply all preprocessing operations in sequence.

    Args:
        text: Input text string

    Returns:
        Fully preprocessed text
    """
    # Apply preprocessing operations in logical order
    text = preprocess_french_pdf_for_bertopic(text)
    text = filter_proper_nouns(nlp, text)
    text = normalize_punctuation(text)
    #text = normalize_breakline(text)
    #text = normalize_whitespace(text)

    return text

def destory_output_dir_if_exists(decade_folder):
    decade_folder = Path(decade_folder)
    output_path = decade_folder / "preprocessing_complete"
    if output_path.is_dir():
        delete = input(f"Output folder {output_path} already exists, wanna delete it? yes/no> ")
        if delete == "yes":
            shutil.rmtree(output_path)
    output_path.mkdir(parents=True, exist_ok=True)
    return output_path

def get_output_path(file_path, output_path):
    #filename = file_path.name
    stem = file_path.stem
    suffix = file_path.suffix
    output_filename = f"{stem}_preprocessed{suffix}"
    output_file_path = output_path / output_filename
    return output_file_path

def preprocess_decade(works, nlp, output_path):
    processed_count = 0
    for file_path, decade_name in tqdm(works):
        file_path = Path(file_path)
        text = file_path.read_text(encoding='utf-8')
        preprocessed_text = preprocess_text(nlp, text)

        processed_count += 1
        output_file_path = get_output_path(file_path, output_path)
        output_file_path.write_text(preprocessed_text, encoding='utf-8')
        #print(f"Processed: {file_path.name} -> {output_file_path}")

        # Free memory after each file to prevent OOM
        del text, preprocessed_text
        if processed_count % 10 == 0:  # More aggressive GC every 10 files
            gc.collect()
        torch.cuda.empty_cache()


    print(f"\nCompleted! Processed {processed_count} files. Cleaned texts saved to: {output_path}")
    return processed_count

def keep_specific_files(works: list[tuple], specific_files_to_preprocess: list[str]):
    return [w for w in works if Path(w[0]).name in specific_files_to_preprocess]


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--root-data-dir", type=str, required=True)
    parser.add_argument("--decade-folders", nargs="+", help="1920-1930, 1931-1940", default=[])
    parser.add_argument("--subdir", type=str, default="clean_complete")
    parser.add_argument("--specific-files-to-preprocess", nargs="+", default=[])
    return parser.parse_args()

def main():
    args = parse_arguments()

    if len(args.decade_folders)==0:
        decade_folders = find_decade_folders(args.root_data_dir)
    else:
        decade_folders = [Path(args.root_data_dir) / folder for folder in args.decade_folders]

    decade_folders = sorted(decade_folders)
    print(f"Found decade folders: {[os.path.basename(d) for d in decade_folders]}")
    
    nlp = load_spacy_model()

    for decade_folder in decade_folders:

        output_path = destory_output_dir_if_exists(decade_folder)

        works = get_all_work_from_decade_folder(decade_folder, args.subdir)

        print(f"\nFound {len(works)} text files in '{decade_folder}' to process...")

        if len(args.specific_files_to_preprocess) > 0:
            works = keep_specific_files(works, args.specific_files_to_preprocess)
            print(f"Found {len(works)} specific files in '{decade_folder}' to process...")
            if len(works) == 0:
                continue
        preprocess_decade(works, nlp, output_path)

  

    
if __name__ == "__main__":
    exit(main())