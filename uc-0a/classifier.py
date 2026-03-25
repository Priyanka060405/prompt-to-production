"""
UC-0A — Complaint Classifier
Implements RICE enforcement rules from agents.md and skills.md
"""
import argparse
import csv
import re
import logging

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

# UC-0A Taxonomy (exact values enforced)
ALLOWED_CATEGORIES = [
    "Pothole", "Flooding", "Streetlight", "Waste", "Noise", 
    "Road Damage", "Heritage Damage", "Heat Hazard", "Drain Blockage", "Other"
]

# Severity keywords that trigger Urgent priority
SEVERITY_KEYWORDS = {"injury", "child", "school", "hospital", "ambulance", "fire", "hazard", "fell", "collapse"}

# Category keyword patterns (mapped to exact category names)
CATEGORY_PATTERNS = {
    "Pothole": [r"\bpothole", r"\bhole\b", r"\bpit\b", r"\brut\b"],
    "Flooding": [r"\bflood", r"\bwater\b", r"\bwet\b", r"\brain\b", r"\binundated"],
    "Streetlight": [r"\blight\b", r"\bstreet light", r"\blamp\b", r"\bdark\b", r"\billumination"],
    "Waste": [r"\bwaste\b", r"\bgarbage\b", r"\btrash\b", r"\brubbish\b", r"\blitter\b"],
    "Noise": [r"\bnoise\b", r"\bsound\b", r"\bloud\b", r"\bmusic\b", r"\bbarking"],
    "Road Damage": [r"\broad\b", r"\bpavement\b", r"\basphalt\b", r"\bcrack", r"\bbroken\b", r"\bdamaged\b", r"\buneven\b"],
    "Heritage Damage": [r"\bheritage\b", r"\bmonument\b", r"\bhistorical\b", r"\bancient\b", r"\btemple\b", r"\bbuilding\b"],
    "Heat Hazard": [r"\bheat\b", r"\bhot\b", r"\btemperature\b", r"\bsun\b", r"\bburning"],
    "Drain Blockage": [r"\bdrain\b", r"\bblocked\b", r"\bclogged\b", r"\bgutter\b", r"\bsewer\b", r"\bsewage\b"],
}


def _extract_cited_words(description: str, matched_patterns: list) -> str:
    """Extract specific words from description that matched patterns."""
    words = []
    for pattern in matched_patterns:
        matches = re.finditer(pattern, description, re.IGNORECASE)
        for match in matches:
            word = match.group().strip()
            if word and word not in words:
                words.append(word)
    return " ".join(words[:3]) if words else "description content"


def classify_complaint(row: dict) -> dict:
    """
    Classify a single complaint row.
    Returns: dict with keys: complaint_id, category, priority, reason, flag
    Enforces RICE rules: exact taxonomy, severity keywords, justification, deterministic output.
    """
    complaint_id = row.get("complaint_id", "UNKNOWN")
    description = row.get("description", "").strip()
    
    # Handle null or empty description
    if not description:
        return {
            "complaint_id": complaint_id,
            "category": "Other",
            "priority": "Standard",
            "reason": "No description provided.",
            "flag": "NEEDS_REVIEW"
        }
    
    # Flag if description is too short to classify
    if len(description.split()) < 3:
        return {
            "complaint_id": complaint_id,
            "category": "Other",
            "priority": "Standard",
            "reason": "Description too short to classify.",
            "flag": "NEEDS_REVIEW"
        }
    
    # Detect category by matching patterns (exact category names only)
    detected_category = "Other"
    matched_patterns = []
    
    for category, patterns in CATEGORY_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, description, re.IGNORECASE):
                detected_category = category
                matched_patterns.append(pattern)
                break
        if detected_category != "Other":
            break
    
    # Determine priority: Urgent if severity keywords present
    priority = "Standard"
    priority_justification = ""
    desc_lower = description.lower()
    
    for keyword in SEVERITY_KEYWORDS:
        if re.search(r"\b" + keyword + r"\b", desc_lower):
            priority = "Urgent"
            priority_justification = f" Description contains '{keyword}' keyword."
            break
    
    # Build reason: cite specific words from description
    cited_words = _extract_cited_words(description, matched_patterns) if matched_patterns else "related issue"
    reason = f"Description mentions {cited_words}.{priority_justification}"
    
    return {
        "complaint_id": complaint_id,
        "category": detected_category,
        "priority": priority,
        "reason": reason,
        "flag": ""
    }


def batch_classify(input_path: str, output_path: str):
    """
    Read input CSV, classify each row, write results CSV.
    Handles errors gracefully: logs errors for bad rows, continues processing, writes partial output.
    """
    try:
        with open(input_path, 'r', encoding='utf-8') as infile:
            reader = csv.DictReader(infile)
            
            if not reader.fieldnames or 'complaint_id' not in reader.fieldnames or 'description' not in reader.fieldnames:
                raise ValueError("Input CSV must have 'complaint_id' and 'description' columns")
            
            results = []
            for row_num, row in enumerate(reader, start=2):
                try:
                    classified_row = classify_complaint(row)
                    results.append(classified_row)
                except Exception as e:
                    logger.warning(f"Error classifying row {row_num}: {e}")
                    complaint_id = row.get("complaint_id", "UNKNOWN")
                    results.append({
                        "complaint_id": complaint_id,
                        "category": "Other",
                        "priority": "Standard",
                        "reason": "Error during classification.",
                        "flag": "ERROR"
                    })
        
        # Write output CSV
        with open(output_path, 'w', encoding='utf-8', newline='') as outfile:
            fieldnames = ["complaint_id", "category", "priority", "reason", "flag"]
            writer = csv.DictWriter(outfile, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(results)
    
    except FileNotFoundError:
        raise FileNotFoundError(f"Input file not found: {input_path}")
    except Exception as e:
        logger.error(f"Error in batch_classify: {e}")
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="UC-0A Complaint Classifier")
    parser.add_argument("--input",  required=True, help="Path to test_[city].csv")
    parser.add_argument("--output", required=True, help="Path to write results CSV")
    args = parser.parse_args()
    batch_classify(args.input, args.output)
    print(f"Done. Results written to {args.output}")
