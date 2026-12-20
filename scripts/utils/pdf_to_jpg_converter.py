#!/usr/bin/env python3
"""
PDF to JPG Converter CLI Tool

This script converts PDF pages to JPG images using pdf2image.
The user can specify the input PDF document, start page, and end page.
Images are created in the same folder as the PDF.
"""

import os
import argparse
from pdf2image import convert_from_path
from PIL import Image
from typing import Optional, Tuple
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def resize_image(image: Image.Image, width: Optional[int] = None, height: Optional[int] = None) -> Image.Image:
    """
    Resize an image while maintaining aspect ratio.
    
    Args:
        image: PIL Image object to resize
        width: Target width (optional)
        height: Target height (optional)
        
    Returns:
        Resized PIL Image object
    """
    original_width, original_height = image.size
    
    if width is not None and height is not None:
        # Both width and height specified - resize to exact dimensions
        return image.resize((width, height), Image.LANCZOS)
    elif width is not None:
        # Only width specified - maintain aspect ratio
        ratio = width / original_width
        new_height = int(original_height * ratio)
        return image.resize((width, new_height), Image.LANCZOS)
    elif height is not None:
        # Only height specified - maintain aspect ratio
        ratio = height / original_height
        new_width = int(original_width * ratio)
        return image.resize((new_width, height), Image.LANCZOS)
    else:
        # No resize needed
        return image

def convert_pdf_to_jpg(pdf_path: str, start_page: int, end_page: int, dpi: int = 200, 
                      width: Optional[int] = None, height: Optional[int] = None) -> bool:
    """
    Convert PDF pages to JPG images.
    
    Args:
        pdf_path: Path to the PDF file
        start_page: Starting page number (1-based)
        end_page: Ending page number (1-based)
        dpi: Resolution for image conversion (default: 200)
        width: Optional width for resizing images (maintains aspect ratio if only width specified)
        height: Optional height for resizing images (maintains aspect ratio if only height specified)
        
    Returns:
        True if conversion successful, False otherwise
    """
    try:
        # Validate PDF file exists
        if not os.path.exists(pdf_path):
            logger.error(f"PDF file not found: {pdf_path}")
            return False
        
        # Get PDF directory for output
        pdf_dir = os.path.dirname(pdf_path)
        pdf_filename = os.path.splitext(os.path.basename(pdf_path))[0]
        
        logger.info(f"Converting pages {start_page}-{end_page} from {pdf_path}")
        logger.info(f"Output directory: {pdf_dir}")
        logger.info(f"DPI: {dpi}")
        
        # Convert PDF pages to images
        images = convert_from_path(
            pdf_path, 
            dpi=dpi, 
            first_page=start_page, 
            last_page=end_page
        )
        
        if not images:
            logger.error(f"No pages could be converted from range {start_page}-{end_page}")
            return False
        
        # Save each image as JPG
        successful_conversions = 0
        for i, image in enumerate(images):
            page_number = start_page + i
            
            # Build filename with resize information if applicable
            resize_suffix = ""
            if width is not None or height is not None:
                if width is not None and height is not None:
                    resize_suffix = f"_{width}x{height}"
                elif width is not None:
                    resize_suffix = f"_w{width}"
                elif height is not None:
                    resize_suffix = f"_h{height}"
            
            output_filename = f"{pdf_filename}_page_{page_number:03d}{resize_suffix}_dpi_{dpi}.jpg"
            output_path = os.path.join(pdf_dir, output_filename)
            
            try:
                # Resize image if width or height specified
                if width is not None or height is not None:
                    image = resize_image(image, width, height)
                
                image.save(output_path, 'JPEG', quality=95)
                logger.info(f"Saved: {output_filename}")
                successful_conversions += 1
            except Exception as e:
                logger.error(f"Failed to save page {page_number}: {str(e)}")
        
        logger.info(f"Successfully converted {successful_conversions}/{len(images)} pages")
        return successful_conversions > 0
        
    except Exception as e:
        logger.error(f"Error converting PDF to JPG: {str(e)}")
        return False

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Convert PDF pages to JPG images using pdf2image',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s document.pdf 1 10                    # Convert pages 1-10 to JPG
  %(prog)s report.pdf 5 5                       # Convert only page 5 to JPG
  %(prog)s book.pdf 1 50 --dpi 300              # Convert pages 1-50 at 300 DPI
  %(prog)s doc.pdf 1 10 --width 800             # Convert and resize to 800px width
  %(prog)s doc.pdf 1 10 --height 600            # Convert and resize to 600px height
  %(prog)s doc.pdf 1 10 --width 800 --height 600 # Convert and resize to exact 800x600
        """
    )
    
    parser.add_argument(
        'pdf_file',
        help='Path to the PDF file to convert'
    )
    
    parser.add_argument(
        'start_page',
        type=int,
        help='Starting page number (1-based indexing)'
    )
    
    parser.add_argument(
        'end_page',
        type=int,
        help='Ending page number (1-based indexing)'
    )
    
    parser.add_argument(
        '--dpi',
        type=int,
        default=200,
        help='DPI resolution for image conversion (default: 200)'
    )
    
    parser.add_argument(
        '--width',
        type=int,
        help='Target width for resizing images (maintains aspect ratio if only width specified)'
    )
    
    parser.add_argument(
        '--height',
        type=int,
        help='Target height for resizing images (maintains aspect ratio if only height specified)'
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='PDF to JPG Converter 1.0'
    )
    
    return parser.parse_args()

def validate_arguments(args) -> bool:
    """Validate command line arguments."""
    
    # Check if PDF file exists
    if not os.path.exists(args.pdf_file):
        print(f"❌ Error: PDF file '{args.pdf_file}' does not exist!")
        return False
    
    # Check if file is actually a PDF
    if not args.pdf_file.lower().endswith('.pdf'):
        print(f"❌ Error: '{args.pdf_file}' is not a PDF file!")
        return False
    
    # Validate page numbers
    if args.start_page < 1:
        print(f"❌ Error: Start page must be >= 1 (got {args.start_page})")
        return False
    
    if args.end_page < 1:
        print(f"❌ Error: End page must be >= 1 (got {args.end_page})")
        return False
    
    if args.start_page > args.end_page:
        print(f"❌ Error: Start page ({args.start_page}) must be <= end page ({args.end_page})")
        return False
    
    # Validate DPI
    if args.dpi < 50 or args.dpi > 600:
        print(f"❌ Error: DPI must be between 50 and 600 (got {args.dpi})")
        return False
    
    # Validate width and height if provided
    if args.width is not None and args.width <= 0:
        print(f"❌ Error: Width must be positive (got {args.width})")
        return False
    
    if args.height is not None and args.height <= 0:
        print(f"❌ Error: Height must be positive (got {args.height})")
        return False
    
    return True

def main():
    """Main function to run the PDF to JPG conversion."""
    
    # Parse command line arguments
    args = parse_arguments()
    
    # Setup verbose logging if requested
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.info("Verbose logging enabled")
    
    # Validate arguments
    if not validate_arguments(args):
        return 1
    
    # Show conversion details
    pdf_dir = os.path.dirname(os.path.abspath(args.pdf_file))
    pdf_name = os.path.basename(args.pdf_file)
    page_count = args.end_page - args.start_page + 1
    
    print("="*50)
    print("📄 PDF to JPG Converter")
    print("="*50)
    print(f"📁 Input PDF: {pdf_name}")
    print(f"📂 Output directory: {pdf_dir}")
    print(f"📄 Pages to convert: {args.start_page}-{args.end_page} ({page_count} pages)")
    print(f"🖼️  DPI resolution: {args.dpi}")
    
    if args.width is not None or args.height is not None:
        resize_info = []
        if args.width is not None:
            resize_info.append(f"width: {args.width}px")
        if args.height is not None:
            resize_info.append(f"height: {args.height}px")
        print(f"📏 Resize: {', '.join(resize_info)}")
    
    print("="*50)
    
    # Perform conversion
    success = convert_pdf_to_jpg(args.pdf_file, args.start_page, args.end_page, args.dpi, args.width, args.height)
    
    if success:
        print("\n✅ PDF to JPG conversion completed successfully!")
        print(f"📂 Images saved to: {pdf_dir}")
        return 0
    else:
        print("\n❌ PDF to JPG conversion failed!")
        return 1

if __name__ == "__main__":
    exit(main())