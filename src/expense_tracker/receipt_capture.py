"""
Receipt Capture Module

Processes receipt images using OCR and extracts key expense details.
Enhanced with custom OCR configuration, improved regex patterns, and graceful error handling.
Includes fallback mechanisms when Tesseract is unavailable.
"""

import re
import logging
from typing import Dict, Optional
from PIL import Image

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s:%(message)s')

# Try to import pytesseract; set flag if unavailable
try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logging.warning("pytesseract not installed. Receipt OCR will use fallback mode.")


def process_receipt(image_path: str) -> Dict[str, str]:
    """
    Process a receipt image to extract key expense details.

    This function uses Tesseract OCR with a custom configuration to extract
    text from a receipt image. If Tesseract is unavailable, it falls back to
    basic image analysis. It then applies regex patterns to extract the
    amount, date, and a brief description. The function also heuristically
    determines the expense category based on keywords in the extracted text.
    
    Args:
        image_path: Path to the receipt image
    
    Returns:
        Dictionary with extracted fields: amount, date, description, category
    """
    result: Dict[str, str] = {}
    
    try:
        # Validate image path
        if not image_path:
            logging.error("Image path not provided")
            return {}
        
        # Open and validate image
        try:
            img = Image.open(image_path)
            img.verify()
            # Re-open after verify (verify closes the file)
            img = Image.open(image_path)
            logging.info(f"Image loaded: {image_path}")
        except Exception as e:
            logging.error(f"Failed to load image: {e}")
            return {}
        
        # Extract text using Tesseract or fallback
        text = _extract_text_from_image(img)
        
        if not text:
            logging.warning("No text extracted from receipt")
            return {}
        
        # Extract amount
        amount = _extract_amount(text)
        if amount:
            result["amount"] = amount
        
        # Extract date
        date = _extract_date(text)
        if date:
            result["date"] = date
        
        # Extract description and category
        description, category = _extract_description_and_category(text)
        if description:
            result["description"] = description
        if category:
            result["category"] = category
        
        logging.info(f"Receipt processed successfully: {result}")
        return result
        
    except Exception as e:
        logging.error(f"Unexpected error processing receipt: {e}")
        return {}


def _extract_text_from_image(img: Image.Image) -> str:
    """
    Extract text from image using Tesseract with preprocessing.
    
    Args:
        img: PIL Image object
    
    Returns:
        Extracted text string
    """
    if TESSERACT_AVAILABLE:
        try:
            # Preprocess image for better OCR results
            img = img.convert('L')  # Convert to grayscale
            
            # Try multiple PSM modes for better results
            custom_configs = [
                r'--psm 6 --oem 3',  # Assume uniform block of text
                r'--psm 4 --oem 3',  # Assume single column
                r'--psm 3 --oem 3',  # Fully automatic page segmentation
            ]
            
            best_text = ""
            for config in custom_configs:
                try:
                    text = pytesseract.image_to_string(img, config=config)
                    if len(text.strip()) > len(best_text.strip()):
                        best_text = text
                except Exception:
                    continue
            
            if best_text:
                logging.info(f"Text extracted using Tesseract OCR ({len(best_text)} chars)")
                return best_text
            else:
                raise Exception("No text extracted")
        except Exception as e:
            logging.warning(f"Tesseract OCR failed: {e}. Using fallback.")
            return _fallback_text_extraction(img)
    else:
        logging.info("Using fallback text extraction (Tesseract unavailable)")
        return _fallback_text_extraction(img)


def _fallback_text_extraction(img: Image.Image) -> str:
    """
    Fallback text extraction when Tesseract is unavailable.
    Returns empty string as manual entry will be required.
    
    Args:
        img: PIL Image object
    
    Returns:
        Empty string (fallback cannot extract text)
    """
    logging.info("Fallback mode: User must manually enter receipt details")
    return ""


def _extract_amount(text: str) -> Optional[str]:
    """
    Extract amount from text using improved regex patterns.
    
    Args:
        text: Extracted text from receipt
    
    Returns:
        Formatted amount string or None
    """
    if not text:
        return None
    
    # Enhanced patterns for better detection
    amount_patterns = [
        # Match "Total: 1234.56" or "Amount: 1,234.56"
        r'(?:Total|Amount|TOTAL|AMOUNT|Due|DUE|Sum|SUM)[:\s]*₹?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        # Match "$1234.56" or "$ 1234.56"
        r'\$\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        # Match "₹1234.56" or "₹ 1234.56" or "Rs 1234.56"
        r'(?:₹|Rs\.?|INR)\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
        # Match standalone amounts near end of text
        r'(?:^|\s)(\d{1,5}\.?\d{0,2})\s*(?:rupees?|only|/-)?(?:\s|$)',
        # Match Grand Total or Net Total
        r'(?:Grand|Net|Final)\s*(?:Total|Amount)[:\s]*₹?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?)',
    ]
    
    for pattern in amount_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        if matches:
            # Get the last match (usually the final total)
            amount_str = matches[-1].replace(',', '').strip()
            try:
                amount = float(amount_str)
                if 0.01 <= amount <= 999999:  # Reasonable range
                    logging.info(f"Extracted amount: {amount}")
                    return f"{amount:.2f}"
            except ValueError:
                continue
    
    logging.warning("No amount extracted from receipt")
    return None


def _extract_date(text: str) -> Optional[str]:
    """
    Extract date from text using improved regex patterns.
    
    Args:
        text: Extracted text from receipt
    
    Returns:
        Date string in YYYY-MM-DD format or None
    """
    if not text:
        return None
    
    from datetime import datetime
    
    # Enhanced date patterns
    date_patterns = [
        # YYYY-MM-DD
        (r'(\d{4}-\d{2}-\d{2})', '%Y-%m-%d'),
        # DD-MM-YYYY or DD/MM/YYYY
        (r'(\d{2}[-/]\d{2}[-/]\d{4})', '%d-%m-%Y'),
        # MM-DD-YYYY or MM/DD/YYYY
        (r'(?:Date|DATE|Date:)[:\s]*(\d{2}[-/]\d{2}[-/]\d{4})', '%m-%d-%Y'),
        # DD Month YYYY (e.g., "25 Jan 2026")
        (r'(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})', '%d %b %Y'),
    ]
    
    for pattern, date_format in date_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            date_str = match.group(1).replace('/', '-')
            try:
                # Parse and convert to YYYY-MM-DD
                parsed_date = datetime.strptime(date_str, date_format)
                formatted = parsed_date.strftime('%Y-%m-%d')
                logging.info(f"Extracted date: {formatted}")
                return formatted
            except ValueError:
                continue
    
    logging.warning("No date extracted from receipt")
    return None


def _extract_description_and_category(text: str) -> tuple:
    """
    Extract description and infer category from text.
    
    Args:
        text: Extracted text from receipt
    
    Returns:
        Tuple of (description, category) strings
    """
    if not text:
        return None, None
    
    # Get first few non-empty lines as description
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    description = " ".join(lines[:3]) if lines else None
    
    # Truncate description to reasonable length
    if description and len(description) > 500:
        description = description[:497] + "..."
    
    # Categorize based on keywords
    lower_text = text.lower()
    category = "Other"
    
    if any(kw in lower_text for kw in ["restaurant", "cafe", "lunch", "dinner", "meal", "food", "pizza", "burger"]):
        category = "Food"
    elif any(kw in lower_text for kw in ["grocery", "supermarket", "mart", "store", "walmart", "costco"]):
        category = "Shopping"
    elif any(kw in lower_text for kw in ["uber", "taxi", "bus", "train", "transport", "lyft", "gas", "fuel"]):
        category = "Transport"
    elif any(kw in lower_text for kw in ["hotel", "resort", "motel", "accommodation"]):
        category = "Travel"
    elif any(kw in lower_text for kw in ["hospital", "doctor", "pharmacy", "medicine", "health"]):
        category = "Health"
    elif any(kw in lower_text for kw in ["movie", "cinema", "theater", "entertainment", "show"]):
        category = "Entertainment"
    
    return description, category
