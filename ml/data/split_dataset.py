import os
import json
import uuid
import pandas as pd
from sklearn.model_selection import train_test_split

def merge_and_split():
    files = ["processed/generated_dataset.jsonl", "processed/public_dataset.jsonl"]
    
    data = []
    for f in files:
        if os.path.exists(f):
            data.extend(pd.read_json(f, lines=True).to_dict("records"))
            
    df = pd.DataFrame(data)
    
    print(f"Total samples before deduplication: {len(df)}")
    df.drop_duplicates(subset=["text"], inplace=True)
    print(f"Total samples after deduplication: {len(df)}")
    
    # Split by template_group_id to ensure no leakage
    template_groups = df["template_group_id"].unique()
    
    # 70% train, 10% val, 10% test, 10% hard_test
    train_groups, temp_groups = train_test_split(template_groups, test_size=0.3, random_state=42)
    val_groups, temp_groups2 = train_test_split(temp_groups, test_size=0.66, random_state=42)
    test_groups, hard_test_groups = train_test_split(temp_groups2, test_size=0.5, random_state=42)
    
    train_df = df[df["template_group_id"].isin(train_groups)]
    val_df = df[df["template_group_id"].isin(val_groups)]
    test_df = df[df["template_group_id"].isin(test_groups)]
    hard_test_df = df[df["template_group_id"].isin(hard_test_groups)]
    
    train_df.to_json("processed/train.jsonl", orient="records", lines=True)
    val_df.to_json("processed/val.jsonl", orient="records", lines=True)
    test_df.to_json("processed/test.jsonl", orient="records", lines=True)
    hard_test_df.to_json("processed/hard_test.jsonl", orient="records", lines=True)
    
    print("\n--- REPORT ---")
    print(f"Total: {len(df)}")
    print(f"Train: {len(train_df)}, Val: {len(val_df)}, Test: {len(test_df)}, Hard Test: {len(hard_test_df)}")
    
    print("\nCounts per Class:")
    print(df["label"].value_counts())
    
    print("\nCounts per Language:")
    print(df["language"].value_counts())
    
    print("\nCounts per Channel:")
    print(df["channel"].value_counts())
    
    print("\nCounts per Provenance:")
    print(df["provenance"].value_counts())
    
    print("\n10 Random Samples per Class:")
    for cls in df["label"].unique():
        print(f"\n--- {cls} ---")
        samples = df[df["label"] == cls].sample(min(10, len(df[df["label"] == cls])))
        for idx, row in samples.iterrows():
            try:
                print(f"- [{row['language']}] {row['text'].strip()}")
            except UnicodeEncodeError:
                print(f"- [{row['language']}] {row['text'].strip().encode('ascii', 'ignore').decode('ascii')}")

if __name__ == "__main__":
    os.makedirs("processed", exist_ok=True)
    merge_and_split()
