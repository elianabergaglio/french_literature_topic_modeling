#!/usr/bin/env python3
"""
Script to count tokens in text files using French Spacy tokenizer
and generate statistics by decade.
"""

import os, glob, argparse
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from tqdm import tqdm
from datetime import datetime

from tmlib.preprocessing_utils import (
    get_all_work_from_decade_folder, 
    load_spacy_model, 
    find_decade_folders,
    spacy_tagging
)

def count_tokens(text, nlp):
    docs = spacy_tagging(text, nlp)
    return sum(len(doc) for doc in docs)

def process_works(works: list[tuple], dataframe, nlp, csv_filename):
    for file_path, decade_name in tqdm(works, desc=f"Processing work..", leave=False):
        data_item = count_tokens_in_work(file_path, decade_name, nlp)
        save_and_update_dataframe(data_item, dataframe, csv_filename)
    return dataframe

def count_tokens_in_work(file_path, decade, nlp):
        filename = os.path.basename(file_path)
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()

        token_count = None
        try:
            token_count = count_tokens(text, nlp)
        except Exception as e:
            print(f"Error processing {filename}", e)

        return {
            'decade': decade,
            'filename': filename,
            'file_path': file_path,
            'token_count': token_count,
            'character_count': len(text)
        }

def save_and_update_dataframe(data_item: dict, dataframe, csv_filename):
    dataframe.loc[len(dataframe)] = data_item
    dataframe.to_csv(csv_filename, index=False)
    
def remove_works_from_analysis_if_already_processed(works: list[tuple], dataframe):
    works_to_process = []
    for file_path, decade_name in works:
        file_path = Path(file_path)
        if file_path.name not in set(dataframe["filename"]):
            works_to_process.append((file_path, decade_name))
    return works_to_process

def make_plot(summary, title, yaxis_label, output_file_name):
    plt.figure(figsize=(12, 6))

    total_counts = summary["total_character_count"]
    works_per_decade = summary["row_count"]
    # Color palette
    # colors = sns.color_palette("Blues_r", len(total_counts))

    # Bar plot
    xlabels = [f"{d} ({n})" for d,n in zip(total_counts.index, works_per_decade)]
    bars = plt.bar(xlabels, total_counts.values, color="lightskyblue")

    # Titles and labels
    plt.title(title, fontsize=16, fontweight='bold')
    plt.xlabel("Decade (number of literary texts)", fontsize=14)
    plt.ylabel(yaxis_label, fontsize=14)
    plt.ylim(0,5e6)

    # Tick styling
    plt.xticks(rotation=45, ha='right', fontsize=12)
    plt.yticks(fontsize=12)

    # Add gridlines
    plt.grid(axis='y', linestyle='--', alpha=0.4)

    # Add numeric labels above bars
    for bar in bars:
        height = bar.get_height()
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            height,
            f"{height:,.0f}",
            ha='center',
            va='bottom',
            fontsize=10
        )

    plt.tight_layout()
    plt.savefig(output_file_name, dpi=300, bbox_inches='tight')
    print(f"Saved bar plot to {output_file_name}")

    # plt.show()

def cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root-data-dir", type=str, required=True)
    parser.add_argument("--csv-file", type=str, required=False, default=None)
    parser.add_argument("--decade-folders", nargs="+", help="1920-1930, 1931-1940", default=[])
    parser.add_argument("--subdir", type=str, default="clean_complete")
    parser.add_argument("--just-make-plot", action="store_true", default=False)
    return parser.parse_args()


def main():
    args = cli()

    if len(args.decade_folders)==0:
        decade_folders = find_decade_folders(args.root_data_dir)
    else:
        decade_folders = [os.path.join(args.root_data_dir, folder) for folder in args.decade_folders]

    decade_folders = sorted(decade_folders)
    print(f"Found decade folders: {[os.path.basename(d) for d in decade_folders]}")

    all_works = [] # [(file_path, decade_name)]
    for decade_folder in decade_folders:
        all_works.extend(get_all_work_from_decade_folder(decade_folder, args.subdir))
    print(f"Number of works to process: {len(all_works)}")

    columns = ["decade","filename","file_path","token_count","character_count"]
    csv_filename = args.csv_file if args.csv_file is not None else "token_counts_by_decade.csv"
    if args.csv_file is not None and os.path.exists(args.csv_file):
        dataframe = pd.read_csv(args.csv_file)
        all_works = remove_works_from_analysis_if_already_processed(all_works, dataframe)
        print(f"Number of works remaining: {len(all_works)}")
    else:
        if args.csv_file is not None:
            print(f"CSV file {args.csv_file} not found, creating a new one")
        dataframe = pd.DataFrame(columns=columns)

    if not args.just_make_plot:
        print("Loading French Spacy model...")
        nlp = load_spacy_model()
        dataframe = process_works(all_works, dataframe, nlp, csv_filename)

    # Print total token counts by decade
    # print("\nTotal token counts by decade:")
    # total_token_counts = dataframe.groupby('decade')['token_count'].sum().sort_index()
    # print(total_token_counts)
    # make_plot(total_token_counts, "Total Token Count by Decade", "Total Number of Tokens", "token_counts_barplot.png")

    # Print total characters counts by decade
    print("\nTotal character counts by decade:")

    summary = (
        dataframe
        .groupby('decade')
        .agg(
            total_character_count=('character_count', 'sum'),
            row_count=('character_count', 'size')  # counts rows, including NaNs
        )
        .sort_index()
    )

    print(summary)

    # make_plot(summary, "Total Character Count by Decade", "Total Number of Characters", f"character_counts_barplot_{datetime.now()}.png")



if __name__ == "__main__":
    main()