#!/usr/bin/env python3
"""
Text chunking script for sentence-level segmentation.
Creates chunks from text files and outputs a pandas DataFrame with metadata.
"""
import argparse
from pathlib import Path

from tmlib.text_chunker import TextChunker

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Chunk text files into sentence-level segments with metadata"
    )
    parser.add_argument(
        '-i', '--decade-input-dir', required=True,
        help='Directory containing txt files to process. E.g. 1961-1970'
    )
    parser.add_argument(
        '--min-chunk-size', type=int, default=100,
        help='Minimum chunk size in characters (default: 100)'
    )
    parser.add_argument(
        '--method', choices=['dot', 'default'], default='dot',
        help='Chunking method: dot for dot-based splitting, default for the library default segmentation (default: dot)'
    )
    parser.add_argument(
        '--min-tokens', type=int, default=3,
        help='Minimum number of tokens per chunk, chunks with fewer tokens are discarded (default: 3)'
    )
    return parser.parse_args()


def main():
    """Main function to run the text chunking process."""
    args = parse_arguments()
    
    # Initialize chunker
    chunker = TextChunker(min_chunk_size=args.min_chunk_size, method=args.method, min_tokens=args.min_tokens)
    
    # Process directory
    df = chunker.process_directory(Path(args.decade_input_dir) / "clean_complete")
    
    if df.empty:
        print("No chunks were created. Exiting.")
        return 1
    
    output_file_name = f"chunks_{args.min_chunk_size}.csv"
    output_file = Path(args.decade_input_dir) / output_file_name  
    # Save to CSV
    try:
        df.to_csv(output_file, index=False, encoding='utf-8')
        print(f"Chunks DataFrame saved to: {output_file}")
        
        # Display sample statistics
        print(f"\nSample statistics:")
        print(f"Number of chunks: {df.shape}")
        print(f"Tokens per chunk - Mean: {df['num_tokens'].mean():.1f} Std: {df['num_tokens'].std():.1f} -- Min: {df['num_tokens'].min()}, Max: {df['num_tokens'].max()}")
        print(f"Characters per chunk - Mean: {df['num_characters'].mean():.1f}, Std: {df['num_characters'].std():.1f}, Min: {df['num_characters'].min()}, Max: {df['num_characters'].max()}")
        if 'year' in df.columns and df['year'].notna().any():
            print(f"Year range: {df['year'].min()} - {df['year'].max()}")
        
    except Exception as e:
        print(f"Error saving DataFrame: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())