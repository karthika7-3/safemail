import os
import pytest
import pandas as pd
import re
import urllib.parse

def is_unicode_block(text, block_ranges):
    if not text:
        return False
    # Remove URLs and numbers to fairly evaluate the native script ratio
    clean_text = re.sub(r'https?://[^\s]+', '', text)
    clean_text = re.sub(r'[A-Za-z0-9]', '', clean_text)
    if len(clean_text.strip()) == 0: return False
    count = sum(1 for char in clean_text if any(start <= ord(char) <= end for start, end in block_ranges))
    return count / len(clean_text) >= 0.40

BLOCKS = {
    "Tamil": [(0x0B80, 0x0BFF)],
    "Hindi": [(0x0900, 0x097F)],
    "Telugu": [(0x0C00, 0x0C7F)],
    "Malayalam": [(0x0D00, 0x0D7F)],
    "Kannada": [(0x0C80, 0x0CFF)],
    "Bengali": [(0x0980, 0x09FF)],
    "Marathi": [(0x0900, 0x097F)]
}

def test_dataset_requirements():
    files = ["processed/train.jsonl", "processed/val.jsonl", "processed/test.jsonl", "processed/hard_test.jsonl"]
    data = []
    for f in files:
        if os.path.exists(f):
            df = pd.read_json(f, lines=True)
            df['split'] = f
            data.append(df)
            
    full_df = pd.concat(data, ignore_index=True)
    
    # Check 1: No template_group_id in more than one split
    group_splits = full_df.groupby("template_group_id")["split"].nunique()
    leaking_groups = group_splits[group_splits > 1]
    assert len(leaking_groups) == 0, f"Found {len(leaking_groups)} leaking template groups!"
    
    # Check 2: Any class has >= 3500 rows and largest < 1.3 * smallest
    class_counts = full_df["label"].value_counts()
    for cls, count in class_counts.items():
        assert count >= 3500, f"Class {cls} has only {count} samples (< 3500)"
    
    assert class_counts.max() <= 1.3 * class_counts.min(), "Largest class is more than 1.3x the smallest"
        
    # Check 3: Any language has >= 800 rows
    lang_counts = full_df["language"].value_counts()
    for lang, count in lang_counts.items():
        assert count >= 800, f"Language {lang} has only {count} samples (< 800)"
        
    # Check 4: Unicode scripts
    for lang, ranges in BLOCKS.items():
        lang_df = full_df[full_df["language"] == lang]
        if len(lang_df) > 0:
            valid_rows = lang_df["text"].apply(lambda t: is_unicode_block(t, ranges)).sum()
            ratio = valid_rows / len(lang_df)
            assert ratio >= 0.90, f"Language {lang} has only {ratio:.2%} valid script rows (< 90%)"
            
    # Check 5: Tanglish/Hinglish characters and recognizable words
    for lang in ["Tanglish", "Hinglish"]:
        lang_df = full_df[full_df["language"] == lang]
        if len(lang_df) > 0:
            # no more than 10% non-latin letters (allowing punctuation/numbers)
            def is_mostly_latin(t):
                letters = [c for c in t if c.isalpha()]
                if not letters: return True
                non_latin = [c for c in letters if ord(c) > 0x024F]
                return len(non_latin) / len(letters) <= 0.10
            
            latin_valid = lang_df["text"].apply(is_mostly_latin).sum()
            latin_ratio = latin_valid / len(lang_df)
            assert latin_ratio >= 0.90, f"{lang} has too many non-Latin characters ({1-latin_ratio:.2%} > 10%)"
            
    # Check 6: Distinct masked texts >= 60%
    def mask_text(t):
        t = re.sub(r'https?://[^\s]+', '<URL>', t)
        t = re.sub(r'\d{3,}', '<NUM>', t)
        t = re.sub(r'(Rs\.?|₹|\$)?\s*\d+([,.]\d+)?', '<AMOUNT>', t)
        return t
    
    full_df['masked'] = full_df['text'].apply(mask_text)
    distinct_ratio = full_df['masked'].nunique() / len(full_df)
    assert distinct_ratio >= 0.60, f"Distinct masked texts is {distinct_ratio:.2%} (< 60%)"
    
    # Check 7: No HTML or Markdown links
    html_count = full_df["text"].str.contains(r'&[a-zA-Z0-9#]+;').sum()
    md_count = full_df["text"].str.contains(r'\[.+\]\(.+\)').sum()
    assert html_count == 0, f"Found {html_count} rows with HTML entities"
    assert md_count == 0, f"Found {md_count} rows with Markdown links"
    
    # Check 8: Scam links to wrong domains
    # Simple check: if brand name in text, its lookalike keyword should be in the URL, not another brand's.
    scam_df = full_df[full_df["label"].isin(["TRADITIONAL_PHISHING", "AI_GENERATED_SCAM"])]
    
    brand_keywords = {
        "SBI": "sbi", "HDFC": "hdfc", "ICICI": "icici", 
        "Axis": "axis", "PNB": "pnb", "Paytm": "paytm", 
        "PhonePe": "phonepe", "Amazon": "amazon", "Flipkart": "flipkart",
        "India Post": "indiapost", "DHL": "dhl", "Income Tax Dept": "incometax",
        "UIDAI": "uidai", "TRAI": "trai", "EPFO": "epf"
    }
    
    for idx, row in scam_df.iterrows():
        text = row["text"].lower()
        # Find urls
        urls = re.findall(r'https?://[^\s]+', text)
        if not urls: continue
        url = urls[0].lower()
        
        mentioned_brands = [b for b, kw in brand_keywords.items() if b.lower() in text]
        if mentioned_brands:
            brand = mentioned_brands[0]
            kw = brand_keywords[brand]
            # Ensure the URL doesn't contain a *different* brand's keyword without containing this one
            for other_b, other_kw in brand_keywords.items():
                if other_b != brand and other_kw in url and kw not in url:
                    pytest.fail(f"Brand mismatch: Text mentions {brand}, but URL {url} belongs to {other_b}")
