import re
from typing import List

def remove_line_numbers(lines: List[str]) -> List[str]:
    """
    Remove various line number patterns and formatting artifacts from text.
    """ 
    good_lines = []
    for l in lines:
        # Remove single line containing only a roman number (Havet_Mireille_Carnaval_1922_raw.txt)
        l = re.sub(r'^\s*[IVXLCDMivxlcdm]+\s*$', '', l, flags=re.MULTILINE)
        
        # Remove lines with only underscores (Jeanne_Galzy_Le_retour_dans_la_vie_1926_raw)
        l = re.sub(r'^\s*_{3,}\s*$', '', l, flags=re.MULTILINE)
        
        # Remove patterns like "– 6 –", "– 1 –", etc. (Sidonie_Gabrielle_Colette_Sido_1929_raw.txt)
        l = re.sub(r'^\s*–\s*\d+\s*–\s*$', '', l, flags=re.MULTILINE)

        # Remove line containing only a number and whitespace
        l = re.sub(r'^\s*\d+\s*$', '', l, flags=re.MULTILINE)

        good_lines.append(l)
    return good_lines

def remove_double_spaces(lines: List[str]) -> List[str]:
    """
    Cleans PDF-extracted text by:
    - Removing spaces between characters (e.g., "H e l l o" → "Hello")
    - Replacing double-spaced characters (e.g., "H  e" → "He")
    """
    good_lines = []
    for l in lines:
        l = re.sub(r'(?<=\S) (?=\S)', '', l)
        l = re.sub(r'(?<=\S)  (?=\S)', ' ', l)
        good_lines.append(l)
    return good_lines

def dedans(lines: List[str]) -> List[str]:
    good_lines = []
    for l in lines:
        if "DEDANS" in l and len(l) <= 15:
            continue
        else:
            good_lines.append(l)
    return good_lines


def handle_chapter_sections(text: str) -> str:
    """
    Handle chapter and section boundaries.
    
    Args:
        text: Input text string
        
    Returns:
        Text with chapter sections handled
    """
    # Remove chapter markers entirely
    chapter_patterns = [
        r'PREMIÈRE PARTIE',
        r'DEUXIÈME PARTIE', 
        r'TROISIÈME PARTIE',
        r'LIVRE [IVX]+',
        r'CHAPITRE [IVX]+',
    ]
    
    for pattern in chapter_patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE)
    
    return text