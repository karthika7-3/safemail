import os
import json
import glob
import pandas as pd
from sklearn.model_selection import train_test_split
import re

def process_data():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    authored_dir = os.path.join(base_dir, "authored")
    processed_dir = os.path.join(os.path.dirname(base_dir), "processed")
    os.makedirs(processed_dir, exist_ok=True)
    
    files = glob.glob(os.path.join(authored_dir, "*.jsonl"))
    data = []
    
    for f in files:
        with open(f, "r", encoding="utf-8") as file:
            for line in file:
                if line.strip():
                    try:
                        row = json.loads(line)
                        row['template_group_id'] = row.get('group', 'unknown')
                        data.append(row)
                    except json.JSONDecodeError:
                        pass
                        
    df = pd.DataFrame(data)
    print(f"Total rows loaded: {len(df)}")
    
    # Shuffle
    df = df.sample(frac=1, random_state=42).reset_index(drop=True)
    
    # Group preserving split
    groups = df['template_group_id'].unique()
    
    train_groups, test_groups = train_test_split(groups, test_size=0.3, random_state=42)
    val_groups, test_groups = train_test_split(test_groups, test_size=0.5, random_state=42)
    test_groups, hard_test_groups = train_test_split(test_groups, test_size=0.3, random_state=42)
    
    train_df = df[df['template_group_id'].isin(train_groups)]
    val_df = df[df['template_group_id'].isin(val_groups)]
    test_df = df[df['template_group_id'].isin(test_groups)]
    hard_test_df = df[df['template_group_id'].isin(hard_test_groups)]
    
    print(f"Train: {len(train_df)}, Val: {len(val_df)}, Test: {len(test_df)}, Hard Test: {len(hard_test_df)}")
    
    train_df.to_json(os.path.join(processed_dir, "train.jsonl"), orient="records", lines=True, force_ascii=False)
    val_df.to_json(os.path.join(processed_dir, "val.jsonl"), orient="records", lines=True, force_ascii=False)
    test_df.to_json(os.path.join(processed_dir, "test.jsonl"), orient="records", lines=True, force_ascii=False)
    hard_test_df.to_json(os.path.join(processed_dir, "hard_test.jsonl"), orient="records", lines=True, force_ascii=False)

    # Generate Report
    with open(os.path.join(base_dir, "phase2d_report.txt"), "w", encoding="utf-8") as f:
        f.write("--- Phase 2D Report ---\n")
        f.write("\nCounts by Class:\n")
        f.write(str(df['label'].value_counts()) + "\n")
        
        f.write("\nCounts by Language:\n")
        f.write(str(df['language'].value_counts()) + "\n")
        
        def mask_text(t):
            t = re.sub(r'https?://[^\s]+', '<URL>', t)
            t = re.sub(r'\d{3,}', '<NUM>', t)
            t = re.sub(r'(Rs\.?|₹|\$)?\s*\d+([,.]\d+)?', '<AMOUNT>', t)
            return t
        
        masked = df['text'].apply(mask_text)
        distinct_ratio = masked.nunique() / len(df) if len(df) > 0 else 0
        f.write(f"\nDistinct-masked ratio: {distinct_ratio:.2%}\n")
        
        f.write("\n8 Samples per Class for required languages (English, Tamil, Hindi, Tanglish, Hinglish):\n")
        for lang in ['English', 'Tamil', 'Hindi', 'Tanglish', 'Hinglish']:
            f.write(f"\nLanguage: {lang}\n")
            for cls in ['LEGITIMATE', 'TRADITIONAL_PHISHING', 'AI_GENERATED_SCAM']:
                f.write(f"\n  Class: {cls}\n")
                samples = df[(df['language'] == lang) & (df['label'] == cls)].head(8)
                for idx, row in samples.iterrows():
                    f.write(f"    - {row['text']}\n")
    print("Report written to phase2d_report.txt")

if __name__ == "__main__":
    process_data()
