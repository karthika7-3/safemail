import os
import pytest
import pandas as pd

def test_dataset_requirements():
    files = ["processed/train.jsonl", "processed/val.jsonl", "processed/test.jsonl", "processed/hard_test.jsonl"]
    
    data = []
    for f in files:
        df = pd.read_json(f, lines=True)
        df['split'] = f
        data.append(df)
        
    full_df = pd.concat(data, ignore_index=True)
    
    # Check 1: No template_group_id in more than one split
    group_splits = full_df.groupby("template_group_id")["split"].nunique()
    leaking_groups = group_splits[group_splits > 1]
    assert len(leaking_groups) == 0, f"Found {len(leaking_groups)} leaking template groups!"
    
    # Check 2: Any class has >= 3000 samples
    class_counts = full_df["label"].value_counts()
    for cls, count in class_counts.items():
        assert count >= 3000, f"Class {cls} has only {count} samples (< 3000)"
        
    # Check 3: Any language has >= 300 samples
    lang_counts = full_df["language"].value_counts()
    for lang, count in lang_counts.items():
        assert count >= 300, f"Language {lang} has only {count} samples (< 300)"
        
    # Check 4: Duplicate exact texts < 2%
    duplicate_count = full_df.duplicated(subset=["text"]).sum()
    duplicate_ratio = duplicate_count / len(full_df)
    assert duplicate_ratio <= 0.02, f"Duplicate ratio is {duplicate_ratio:.2%}, higher than 2%"
