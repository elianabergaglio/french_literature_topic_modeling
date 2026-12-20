#!/usr/bin/env python3
"""
PDF Text Extraction for Topic Modeling

This script extracts text from PDF files using PyPDF2 for topic modeling analysis.
It processes French literary works and prepares them for BERTopic analysis.
"""

import os
import re
import pandas as pd
import PyPDF2
import argparse
from typing import Dict, List
import logging
from datetime import datetime
from tqdm import tqdm
from pathlib import Path

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PDFTextExtractor:
    """Extract raw text from PDF files."""
    
    def __init__(self, pdf_files: List, output_directory: str = "extracted_texts",
                 start_page: int = None, end_page: int = None):
        """
        Initialize the PDF text extractor.

        Args:
            pdf_files: List of PDF files to process
            output_directory: Directory to save raw text files
            start_page: Starting page number (1-based indexing, None for start)
            end_page: Ending page number (1-based indexing, None for end)
        """
        self.pdf_files = pdf_files
        self.output_directory = output_directory
        self.start_page = start_page
        self.end_page = end_page
        self.errors = []  # Track errors during processing

        # Validate page range
        if self.start_page is not None and self.start_page < 1:
            raise ValueError("Start page must be >= 1")
        if self.end_page is not None and self.end_page < 1:
            raise ValueError("End page must be >= 1")
        if (self.start_page is not None and self.end_page is not None and
            self.start_page > self.end_page):
            raise ValueError("Start page must be <= end page")

        # Create output directory for raw texts only
        os.makedirs(self.output_directory, exist_ok=True)
        
    def extract_pdf_text(self, pdf_path: str) -> str:
        """
        Extract text from a PDF file using PyPDF2.
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Extracted text as string
        """
        try:
            text = ""
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                total_pages = len(pdf_reader.pages)
                
                # Calculate page range
                start_idx = (self.start_page - 1) if self.start_page is not None else 0
                end_idx = min(self.end_page, total_pages) if self.end_page is not None else total_pages
                
                # Validate page range against actual document
                if start_idx >= total_pages:
                    logger.warning(f"Start page {self.start_page} exceeds document length ({total_pages} pages)")
                    return ""
                
                pages_to_process = end_idx - start_idx
                filename = os.path.basename(pdf_path)
                
                # Create progress bar for pages
                page_range_desc = f"pages {start_idx+1}-{end_idx}" if self.start_page or self.end_page else "all pages"
                with tqdm(total=pages_to_process, desc=f"PyPDF2 extracting {filename} ({page_range_desc})", unit="page") as pbar:
                    for page_idx in range(start_idx, end_idx):
                        page = pdf_reader.pages[page_idx]
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
                        pbar.update(1)
                        
            logger.info(f"Successfully extracted text from {pdf_path} using PyPDF2 ({page_range_desc})")
            return text
            
        except Exception as e:
            error_msg = f"Error extracting text from {pdf_path} using PyPDF2: {str(e)}"
            logger.error(error_msg)
            self.errors.append({
                'file': pdf_path,
                'operation': 'pypdf2_text_extraction',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return ""
    
     
    
    def extract_metadata_from_filename(self, file_path: str) -> dict:
        """
        Extract metadata from PDF filename.
        
        Args:
            filename: PDF filename
            
        Returns:
            Dictionary containing metadata
        """
        # get filename 
        file_name = os.path.basename(file_path)

        # Remove file extension
        file_name = os.path.splitext(file_name)[0]
        
        # Try to parse author and title from filename
        # Expected format: "Author-Name_Title_Year.pdf"
        parts = file_name.split('_')
        
        metadata = {
            'filename': file_name,
            'author': '',
            'title': '',
            'year': '',
            'processing_timestamp': datetime.now().isoformat(),
            'raw_text_file': ''  # Will be set later
        }
        
        if len(parts) >= 2:
            metadata['author'] = parts[0].replace('-', ' ').strip()
            
            # Look for year in the last part
            year_match = re.search(r'\d{4}', parts[-1])
            if year_match:
                metadata['year'] = year_match.group()
                # Title is everything between author and year
                if len(parts) >= 3:
                    metadata['title'] = '_'.join(parts[1:-1]).strip()
                else:
                    metadata['title'] = parts[1].split(year_match.group())[0].strip()
            else:
                metadata['title'] = '_'.join(parts[1:]).strip()

        return metadata
    
    def save_raw_text_file(self, raw_text: str, metadata: dict) -> str:
        """
        Save raw extracted text to individual .txt file.
        
        Args:
            raw_text: Raw extracted text
            metadata: Document metadata
            
        Returns:
            Filename of saved raw text file
        """
        try:
            # Create safe base filename
            author = re.sub(r'[^\w\s-]', '', metadata['author']).strip()
            title = re.sub(r'[^\w\s-]', '', metadata['title']).strip()
            year = metadata['year']
            
            # Create base filename with author, title and year
            if author and title and year:
                base_filename = f"{author}_{title}_{year}"
            elif author and title:
                base_filename = f"{author}_{title}"
            else:
                # Fallback to original filename
                base_filename = os.path.splitext(metadata['filename'])[0]
            
            # Replace spaces and special chars for filesystem safety
            base_filename = re.sub(r'\s+', '_', base_filename)
            base_filename = re.sub(r'[^\w\-_.]', '', base_filename)
            
            # Create filename for raw version
            raw_filename = f"{base_filename}_raw.txt"
            
            # Save raw text file
            raw_path = os.path.join(self.output_directory, raw_filename)
            with open(raw_path, 'w', encoding='utf-8') as f:
                f.write(raw_text)
            
            logger.info(f"Saved raw text file: {raw_path}")
            return raw_filename
            
        except Exception as e:
            error_msg = f"Error saving raw text file for {metadata['filename']}: {str(e)}"
            logger.error(error_msg)
            self.errors.append({
                'file': metadata['filename'],
                'operation': 'save_raw_text_file',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
            return ""
    
    def process_all_pdfs(self) -> pd.DataFrame:
        """
        Process all PDF files in the directory.
        
        Returns:
            DataFrame containing processed texts and metadata
        """
        documents = []
        
        
        for pdf_file_path in self.pdf_files:
            logger.info(f"Processing: {pdf_file_path}")
            
            # Extract text
            raw_text = self.extract_pdf_text(pdf_file_path)
            
            if raw_text:
                # Extract metadata
                metadata = self.extract_metadata_from_filename(pdf_file_path)
                metadata['raw_text_length'] = len(raw_text)
                metadata['file_path'] = pdf_file_path

                # Save raw text file
                raw_filename = self.save_raw_text_file(raw_text, metadata)
                metadata['raw_text_file'] = raw_filename
                
                # Add metadata to documents list for CSV
                documents.append(metadata)
                
                logger.info(f"Processed {pdf_file_path}: {len(raw_text)} characters")
            else:
                logger.error(f"No text extracted from {pdf_file_path}")
                error_entry = {
                    "pdf_file": pdf_file_path,
                    "error": "No text extracted from PDF",
                    "timestamp": pd.Timestamp.now().isoformat()
                }
                self.errors.append(error_entry)
    
        # Create DataFrame
        df = pd.DataFrame(documents)
        
        # Remove documents with very short text (likely extraction errors)
        min_length = 1000  # Minimum 1000 characters
        if len(df) > 0:
            initial_count = len(df)
            df = df[df['raw_text_length'] >= min_length]
            filtered_count = initial_count - len(df)
            if filtered_count > 0:
                logger.info(f"Filtered out {filtered_count} documents with less than {min_length} characters")
        
        logger.info(f"Successfully processed {len(df)} documents")
        return df
    
    def save_processed_data(self, df: pd.DataFrame, output_file: str = "processed_texts.csv"):
        """
        Save processed data to CSV file.
        
        Args:
            df: DataFrame containing processed texts
            output_file: Output CSV filename
        """
        df.to_csv(output_file, index=False)
        logger.info(f"Saved processed data to {output_file}")
    
    def save_error_report(self, error_file: str = "extraction_errors.json"):
        """
        Save error report to JSON file.
        
        Args:
            error_file: Output JSON filename for errors
        """
        import json
        
        if self.errors:
            with open(error_file, 'w', encoding='utf-8') as f:
                json.dump(self.errors, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved error report to {error_file}")
            print(f"\n⚠️  {len(self.errors)} errors occurred during processing. See {error_file} for details.")
        else:
            logger.info("No errors occurred during processing")
            print("\n✅ No errors occurred during processing!")
    
    def get_processing_summary(self, df: pd.DataFrame) -> Dict:
        """
        Get summary statistics of processing.
        
        Args:
            df: DataFrame containing processed texts
            
        Returns:
            Dictionary with summary statistics
        """
        if len(df) == 0:
            return {
                'total_documents': 0,
                'total_errors': len(self.errors),
                'authors': [],
                'avg_text_length': 0,
                'total_text_length': 0
            }
        
        return {
            'total_documents': len(df),
            'total_errors': len(self.errors),
            'authors': df['author'].value_counts().to_dict(),
            'avg_text_length': int(df['raw_text_length'].mean()) if len(df) > 0 else 0,
            'total_text_length': int(df['raw_text_length'].sum()) if len(df) > 0 else 0,
            'year_range': f"{df['year'].min()} - {df['year'].max()}" if len(df) > 0 and df['year'].notna().any() else "Unknown",
            'raw_files_saved': len(df[df['raw_text_file'] != '']),
            'output_directory': self.output_directory
        }

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Extract raw text from PDF files using PyPDF2 for topic modeling analysis',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s documents/              # Extract from documents/ using PyPDF2
  %(prog)s texts/ --start-page 5 --end-page 20  # Extract only pages 5-20
  %(prog)s data/ --start-page 10   # Extract from page 10 to end
  %(prog)s data/ --end-page 50     # Extract from start to page 50
  %(prog)s texts/ --csv custom.csv # Extract with custom metadata filename
  %(prog)s data/ --verbose         # Extract with debug logging
        """
    )
    
    parser.add_argument(
        'pdf_directory',
        help='Decade directory containing a "pdf" subfolder with PDF files to process. E.g. ./topic_modeling_data/1920-1930'
    )

    parser.add_argument(
        '--pdf-file',
        required=False,
        default=None,
        help='A single PDF file to process'
    )

    parser.add_argument(
        '-o', '--output',
        dest='output_directory',
        help='Output directory for extracted texts (default: output/<pdf_directory>/extracted_raw)'
    )
    
    parser.add_argument(
        '--csv',
        dest='csv_filename',
        default='raw_texts_metadata.csv',
        help='Filename for metadata CSV file (default: raw_texts_metadata.csv)'
    )
    
    parser.add_argument(
        '--errors',
        dest='error_filename',
        default='extraction_errors.json',
        help='Filename for error report (default: extraction_errors.json)'
    )
    
    parser.add_argument(
        '--min-length',
        dest='min_length',
        type=int,
        default=1000,
        help='Minimum text length to include document (default: 1000 characters)'
    )
    
    
    parser.add_argument(
        '--start-page',
        dest='start_page',
        type=int,
        default=None,
        help='Starting page number for extraction (1-based indexing, default: process all pages)'
    )
    
    parser.add_argument(
        '--end-page',
        dest='end_page',
        type=int,
        default=None,
        help='Ending page number for extraction (1-based indexing, default: process all pages)'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable debug logging'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='PDF Text Extractor 2.0'
    )
    
    return parser.parse_args()

def setup_logging(verbose: bool):
    """Configure logging based on verbosity level."""
    if verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.info("Debug logging enabled")

def get_default_output_directory(pdf_directory: str) -> str:
    """
    Generate default output directory inside the PDF directory.

    Args:
        pdf_directory: Path to PDF directory

    Returns:
        Default output directory path (extracted_raw inside pdf_directory)
    """
    pdf_path = Path(pdf_directory)
    return str(pdf_path / "extracted_raw")

def main():
    """Main function to run the raw text extraction process."""
    
    # Parse command line arguments
    args = parse_arguments()
    
    # Setup logging
    setup_logging(args.verbose)
    
    # Validate PDF directory
    if not os.path.exists(args.pdf_directory):
        logger.error(f"PDF directory not found: {args.pdf_directory}")
        print(f"❌ Error: Directory '{args.pdf_directory}' does not exist!")
        return 1

    # Check if directory contains PDF files
    pdf_directory = os.path.join(args.pdf_directory, "pdf")

    if args.pdf_file is None:
        logger.warning(f"Parsing all files in {pdf_directory}")
        pdf_files = [os.path.join(pdf_directory, f) for f in os.listdir(pdf_directory) if f.lower().endswith('.pdf')]
        if not pdf_files:
            logger.warning(f"No PDF files found in: {pdf_directory}")
            print(f"⚠️  Warning: No PDF files found in '{pdf_directory}'")
            return 1
    else:
        logger.warning(f"Parsing a specific file: {args.pdf_file}")
        pdf_files = [os.path.join(pdf_directory, args.pdf_file)]

    # Determine output directory
    if args.output_directory:
        output_directory = args.output_directory
    else:
        output_directory = get_default_output_directory(args.pdf_directory)
    
    logger.info(f"PDF directory: {pdf_directory}")
    logger.info(f"PDF files: {pdf_files}")
    logger.info(f"Output directory: {output_directory}")
    logger.info(f"Found {len(pdf_files)} PDF files")
    logger.info(f"Extraction method: PyPDF2")

    # Log page range if specified
    if args.start_page or args.end_page:
        start_desc = str(args.start_page) if args.start_page else "1"
        end_desc = str(args.end_page) if args.end_page else "end"
        logger.info(f"Page range: {start_desc}-{end_desc}")
    else:
        logger.info("Page range: all pages")
    
    # Set up the extractor with all parameters
    extractor = PDFTextExtractor(pdf_files, output_directory, args.start_page, args.end_page)
    
    # Process all PDFs
    logger.info("Starting PDF raw text extraction...")
    df = extractor.process_all_pdfs()
    
    # Apply custom minimum length filter if different from default
    if args.min_length != 1000:
        logger.info(f"Applying custom minimum length filter: {args.min_length} characters")
        initial_count = len(df)
        
        # Find documents that don't meet minimum length and add to errors
        short_docs = df[df['raw_text_length'] < args.min_length]
        for _, doc in short_docs.iterrows():
            error_entry = {
                "pdf_file": doc['pdf_file'],
                "error": f"Document too short: {doc['raw_text_length']} characters (minimum: {args.min_length})",
                "timestamp": pd.Timestamp.now().isoformat()
            }
            extractor.errors.append(error_entry)
        
        df = df[df['raw_text_length'] >= args.min_length]
        filtered_count = initial_count - len(df)
        if filtered_count > 0:
            logger.info(f"Filtered out {filtered_count} documents due to insufficient length")
    
    # Save reports with custom filenames
    error_path = os.path.join(output_directory, args.error_filename)
    if extractor.errors:
        import json
        with open(error_path, 'w', encoding='utf-8') as f:
            json.dump(extractor.errors, f, indent=2, ensure_ascii=False)
        logger.info(f"Saved error report to {error_path}")
        print(f"\n⚠️  {len(extractor.errors)} errors occurred. See {error_path} for details.")
    else:
        logger.info("No errors occurred during extraction")
        print("\n✅ No errors occurred during extraction!")
    
    if len(df) > 0:
        # Save processed metadata to CSV with custom filename
        csv_path = os.path.join(output_directory, args.csv_filename)
        df.to_csv(csv_path, index=False)
        logger.info(f"Saved metadata to {csv_path}")
        
        # Get and display summary statistics
        summary = extractor.get_processing_summary(df)
        
        print("\n" + "="*60)
        print("📊 RAW TEXT EXTRACTION SUMMARY")
        print("="*60)
        print(f"📁 PDF source: {args.pdf_directory}")
        print(f"📂 Output directory: {output_directory}")
        print(f"✅ Documents processed: {summary['total_documents']}")
        print(f"⚠️  Errors encountered: {summary['total_errors']}")
        print(f"📊 CSV metadata: {args.csv_filename}")
        print(f"📝 Average text length: {summary['avg_text_length']:,} characters")
        print(f"📈 Total text length: {summary['total_text_length']:,} characters")
        print(f"📅 Year range: {summary['year_range']}")
        print(f"🔍 Min length filter: {args.min_length} characters")
        print(f"🔧 Extraction method: PyPDF2")
        
        # Show page range information
        if args.start_page or args.end_page:
            start_desc = str(args.start_page) if args.start_page else "1"
            end_desc = str(args.end_page) if args.end_page else "end"
            print(f"📄 Page range: {start_desc}-{end_desc}")
        else:
            print(f"📄 Page range: all pages")
        
        print(f"\n📚 Documents by author:")
        for author, count in summary['authors'].items():
            print(f"   {author}: {count} works")
        
        print(f"\n💾 Raw text files saved: {summary['raw_files_saved']}")
        print(f"   Location: {output_directory}/raw/")
        
        # Show first few rows of metadata
        print(f"\n📋 Sample results:")
        sample_df = df[['filename', 'author', 'title', 'year', 'raw_text_length', 'raw_text_file']].head(3)
        for _, row in sample_df.iterrows():
            print(f"   📄 {row['filename']}")
            print(f"      Author: {row['author']}, Title: {row['title']}, Year: {row['year']}")
            print(f"      Length: {row['raw_text_length']:,} chars → {row['raw_text_file']}")
        
        if len(df) > 3:
            print(f"   ... and {len(df) - 3} more files")
        
        print(f"\n🎯 Next steps:")
        print(f"   1. Run content analysis: python text_content_analyzer.py")
        print(f"   2. Clean texts: python intelligent_text_cleaner.py")
        print(f"   3. Proceed with topic modeling using BERTopic")
        
        return 0
        
    else:
        logger.error("❌ No documents were successfully processed!")
        print("\n❌ No documents were successfully processed!")
        print("Check the error log for details.")
        return 1

if __name__ == "__main__":
    exit(main())