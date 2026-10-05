import os
import json
import pandas as pd
import numpy as np
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.model_selection import GroupKFold
from sklearn.metrics import accuracy_score
import lightgbm as lgb
from ml.features import FeatureExtractor

def load_data(path):
    df = pd.read_json(path, lines=True)
    return df

def train_models():
    train_df = load_data("ml/processed/train.jsonl")
    val_df = load_data("ml/processed/val.jsonl")
    
    # Combine for cross-validation if needed, but we'll use train for CV and val for selection
    X_train_texts, y_train_labels, groups_train = train_df['text'].tolist(), train_df['label'].tolist(), train_df['template_group_id'].tolist()
    X_val_texts, y_val_labels = val_df['text'].tolist(), val_df['label'].tolist()
    langs_train, langs_val = train_df['language'].tolist(), val_df['language'].tolist()
    
    label_map = {"LEGITIMATE": 0, "TRADITIONAL_PHISHING": 1, "AI_GENERATED_SCAM": 2}
    y_train = np.array([label_map[l] for l in y_train_labels])
    y_val = np.array([label_map[l] for l in y_val_labels])
    
    fe = FeatureExtractor(model_dir="ml/artifacts/v1")
    fe.fit(X_train_texts)
    
    print("Extracting training features...")
    X_train = fe.transform(X_train_texts, langs_train, cache_file="ml/artifacts/v1/train_emb.npy")
    print("Extracting validation features...")
    X_val = fe.transform(X_val_texts, langs_val, cache_file="ml/artifacts/v1/val_emb.npy")
    
    models = {
        "LogisticRegression": LogisticRegression(max_iter=1000, class_weight="balanced"),
        "LightGBM": lgb.LGBMClassifier(n_estimators=100, class_weight="balanced", random_state=42)
    }
    
    best_model_name = None
    best_val_score = -1
    best_model = None
    
    gkf = GroupKFold(n_splits=5)
    
    for name, model in models.items():
        print(f"Evaluating {name}...")
        cv_scores = []
        for train_idx, test_idx in gkf.split(X_train, y_train, groups=groups_train):
            X_fold_train, X_fold_test = X_train[train_idx], X_train[test_idx]
            y_fold_train, y_fold_test = y_train[train_idx], y_train[test_idx]
            
            model.fit(X_fold_train, y_fold_train)
            preds = model.predict(X_fold_test)
            cv_scores.append(accuracy_score(y_fold_test, preds))
            
        print(f"{name} CV Accuracy: {np.mean(cv_scores):.4f}")
        
        # Fit on full train and check val
        model.fit(X_train, y_train)
        val_preds = model.predict(X_val)
        val_acc = accuracy_score(y_val, val_preds)
        print(f"{name} Val Accuracy: {val_acc:.4f}")
        
        if val_acc > best_val_score:
            best_val_score = val_acc
            best_model_name = name
            best_model = model
            
    print(f"Best model: {best_model_name}")
    
    # Calibrate best model
    calibrated = CalibratedClassifierCV(best_model, cv=5)
    calibrated.fit(X_train, y_train) 
    
    joblib.dump(calibrated, "ml/artifacts/v1/main_model.joblib")
    
    # Separate AI-generation head for TRADITIONAL_PHISHING (1) vs AI_GENERATED_SCAM (2)
    ai_train_idx = np.where(y_train > 0)[0]
    X_train_ai = X_train[ai_train_idx]
    y_train_ai = y_train[ai_train_idx] - 1 # 0 for traditional, 1 for AI
    
    ai_model = LogisticRegression(max_iter=1000, class_weight="balanced")
    ai_model.fit(X_train_ai, y_train_ai)
    joblib.dump(ai_model, "ml/artifacts/v1/ai_head.joblib")
    
    # Baseline: Length and URL count only
    X_train_base = np.array([[len(t), t.lower().count('http')] for t in X_train_texts])
    base_model = LogisticRegression(max_iter=1000, class_weight="balanced")
    base_model.fit(X_train_base, y_train)
    joblib.dump(base_model, "ml/artifacts/v1/baseline_model.joblib")
    
    # Save label map
    with open("ml/artifacts/v1/label_map.json", "w") as f:
        json.dump(label_map, f)
        
    print("Training complete and models saved.")

if __name__ == "__main__":
    train_models()
