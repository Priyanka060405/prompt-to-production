# skills.md

skills:
  - name: classify_complaint
    description: Classify a single complaint row by assigning category, priority, reason, and flag according to UC-0A schema.
    input: Dictionary with keys complaint_id (string) and description (string). Example: {\"complaint_id\": \"C001\", \"description\": \"A large pothole on Main Street is dangerous.\"}
    output: Dictionary with keys complaint_id, category, priority, reason, flag. Example: {\"complaint_id\": \"C001\", \"category\": \"Pothole\", \"priority\": \"Urgent\", \"reason\": \"Complaint describes a pothole and refers to danger hazard.\", \"flag\": \"\"}
    error_handling: If description is null or empty, return category=Other, priority=Standard, reason=\"No description provided\", flag=NEEDS_REVIEW. If description is too short to classify (<3 words), return category=Other and flag=NEEDS_REVIEW. If multiple categories seem plausible, select the single most specific one and cite evidence in reason; do not flag as NEEDS_REVIEW.

  - name: batch_classify
    description: Read CSV file of complaints, classify each row using classify_complaint, write output CSV with results.
    input: File path to input CSV containing columns complaint_id and description. File must be readable UTF-8 encoded CSV.
    output: File path for output CSV written with columns complaint_id, category, priority, reason, flag. Uses UTF-8 encoding and standard CSV formatting.
    error_handling: If input file does not exist, raise FileNotFoundError. For each row, if classify_complaint raises an exception, log the error and write category=Other with flag=ERROR for that row, then continue processing remaining rows. Do not fail completely on bad rows; produce output CSV even if some rows error. If all rows fail, write output CSV header and zero data rows.
