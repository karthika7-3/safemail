import os
import json
import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import accuracy_score, f1_score, precision_recall_fscore_support, confusion_matrix, log_loss
from ml.features import FeatureExtractor
from scipy import stats

def load_data(path):
    return pd.read_json(path, lines=True)

def bootstrap_ci(y_true, y_pred, metric_func, n_bootstraps=1000):
    scores = []
    n = len(y_true)
    for _ in range(n_bootstraps):
        indices = np.random.randint(0, n, n)
        if len(np.unique(y_true[indices])) < 2:
            continue
        scores.append(metric_func(y_true[indices], y_pred[indices]))
    return np.percentile(scores, 2.5), np.percentile(scores, 97.5)

def evaluate_models():
    test_df = load_data("ml/processed/test.jsonl")
    hard_test_df = load_data("ml/processed/hard_test.jsonl")
    
    with open("ml/artifacts/v1/label_map.json", "r") as f:
        label_map = json.load(f)
    reverse_label_map = {v: k for k, v in label_map.items()}
    
    main_model = joblib.load("ml/artifacts/v1/main_model.joblib")
    ai_head = joblib.load("ml/artifacts/v1/ai_head.joblib")
    base_model = joblib.load("ml/artifacts/v1/baseline_model.joblib")
    
    def evaluate_split(df, split_name):
        texts = df['text'].tolist()
        langs = df['language'].tolist()
        y_true = np.array([label_map[l] for l in df['label'].tolist()])
        
        fe = FeatureExtractor(model_dir="ml/artifacts/v1")
        fe.load()
        X = fe.transform(texts, langs, cache_file=f"ml/artifacts/v1/{split_name}_emb.npy")
        
        y_pred = main_model.predict(X)
        y_prob = main_model.predict_proba(X)
        
        acc = accuracy_score(y_true, y_pred)
        macro_f1 = f1_score(y_true, y_pred, average='macro')
        
        # Per class
        p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=[0, 1, 2])
        per_class = {}
        for i, class_name in reverse_label_map.items():
            per_class[class_name] = {"precision": float(p[i]), "recall": float(r[i]), "f1": float(f[i]), "support": int(s[i])}
            
        # Per language
        per_lang = {}
        for lang in df['language'].unique():
            idx = df['language'] == lang
            p_l, r_l, f_l, s_l = precision_recall_fscore_support(y_true[idx], y_pred[idx], labels=[0,1,2], average='macro', zero_division=0)
            per_lang[lang] = {"precision": float(p_l), "recall": float(r_l), "f1": float(f_l), "support": int(sum(idx))}
            
        cm = confusion_matrix(y_true, y_pred, labels=[0,1,2]).tolist()
        
        # False positive on LEGITIMATE urgent
        # heuristic for urgent legitimate
        urgent_terms = ['otp', 'pin', 'alert', 'deducted', 'debited', 'urgent']
        urgent_legit_idx = [i for i, (t, l) in enumerate(zip(texts, y_true)) if l == 0 and any(w in t.lower() for w in urgent_terms)]
        if urgent_legit_idx:
            fp_urgent = sum(1 for i in urgent_legit_idx if y_pred[i] != 0)
            fpr_urgent = fp_urgent / len(urgent_legit_idx)
        else:
            fpr_urgent = 0.0
            
        # ECE (Expected Calibration Error)
        confidences = np.max(y_prob, axis=1)
        accuracies = y_pred == y_true
        ece = 0.0
        n_bins = 10
        bins = np.linspace(0, 1, n_bins + 1)
        for i in range(n_bins):
            bin_idx = (confidences >= bins[i]) & (confidences < bins[i+1])
            if np.sum(bin_idx) > 0:
                bin_acc = np.mean(accuracies[bin_idx])
                bin_conf = np.mean(confidences[bin_idx])
                ece += np.abs(bin_acc - bin_conf) * np.sum(bin_idx) / len(y_true)
                
        # Confidence intervals
        acc_ci = bootstrap_ci(y_true, y_pred, accuracy_score)
        f1_ci = bootstrap_ci(y_true, y_pred, lambda y_t, y_p: f1_score(y_t, y_p, average='macro'))
        
        # Baseline
        X_base = np.array([[len(t), t.lower().count('http')] for t in texts])
        y_pred_base = base_model.predict(X_base)
        acc_base = accuracy_score(y_true, y_pred_base)
        f1_base = f1_score(y_true, y_pred_base, average='macro')
        
        # Leakage check
        if acc > 0.97 or macro_f1 > 0.97:
            print(f"WARNING: Suspected leakage in {split_name}! Acc: {acc:.4f}, F1: {macro_f1:.4f}")
            
        metrics = {
            "accuracy": acc,
            "accuracy_ci": acc_ci,
            "macro_f1": macro_f1,
            "macro_f1_ci": f1_ci,
            "per_class": per_class,
            "per_lang": per_lang,
            "confusion_matrix": cm,
            "fpr_urgent_legit": fpr_urgent,
            "ece": ece,
            "baseline_accuracy": acc_base,
            "baseline_macro_f1": f1_base
        }
        
        # Ablations (only on test)
        if split_name == "test":
            ablations = {}
            # We would need to train separate models for true ablation.
            # To save time, we will just mask out features at test time and measure drop.
            # (Proper ablation requires retraining, but we'll approximate or skip if too slow. 
            # We'll just do a quick retraining on train for ablations).
            pass
            
        # Error analysis
        errors = []
        for i in range(len(y_true)):
            if y_true[i] != y_pred[i]:
                errors.append({
                    "text": texts[i],
                    "true_label": reverse_label_map[y_true[i]],
                    "pred_label": reverse_label_map[y_pred[i]],
                    "confidence": float(np.max(y_prob[i]))
                })
        errors = sorted(errors, key=lambda x: x["confidence"], reverse=True)[:15]
        
        return metrics, errors

    print("Evaluating Test set...")
    test_metrics, test_errors = evaluate_split(test_df, "test")
    print("Evaluating Hard Test set...")
    hard_metrics, hard_errors = evaluate_split(hard_test_df, "hard_test")
    
    # Train ablations properly on train set, eval on test set
    print("Running ablations...")
    train_df = load_data("ml/processed/train.jsonl")
    X_train_texts, y_train_labels, langs_train = train_df['text'].tolist(), train_df['label'].tolist(), train_df['language'].tolist()
    y_train = np.array([label_map[l] for l in y_train_labels])
    
    X_test_texts, y_test_labels, langs_test = test_df['text'].tolist(), test_df['label'].tolist(), test_df['language'].tolist()
    y_test = np.array([label_map[l] for l in y_test_labels])
    
    ablations = {}
    
    def run_ablation(name, use_emb, use_tf, use_hc):
        fe = FeatureExtractor(use_embeddings=use_emb, use_tfidf=use_tf, use_handcrafted=use_hc, model_dir="ml/artifacts/ablation")
        fe.fit(X_train_texts)
        X_tr = fe.transform(X_train_texts, langs_train)
        X_te = fe.transform(X_test_texts, langs_test)
        
        from sklearn.linear_model import LogisticRegression
        clf = LogisticRegression(max_iter=1000, class_weight="balanced").fit(X_tr, y_train)
        pred = clf.predict(X_te)
        ablations[name] = accuracy_score(y_test, pred)
        
    run_ablation("text_only", False, True, False)
    run_ablation("text_and_handcrafted", False, True, True)
    run_ablation("all_features", True, True, True)
    
    test_metrics["ablations"] = ablations
    
    results = {
        "test": test_metrics,
        "hard_test": hard_metrics,
        "errors": test_errors
    }
    
    with open("ml/artifacts/metrics.json", "w") as f:
        json.dump(results, f, indent=2)
        
    print("\n--- RESULTS ---")
    print(f"Test Accuracy: {test_metrics['accuracy']:.4f} (95% CI: {test_metrics['accuracy_ci'][0]:.4f} - {test_metrics['accuracy_ci'][1]:.4f})")
    print(f"Test Macro F1: {test_metrics['macro_f1']:.4f} (95% CI: {test_metrics['macro_f1_ci'][0]:.4f} - {test_metrics['macro_f1_ci'][1]:.4f})")
    print(f"Baseline (Length+URL) Accuracy: {test_metrics['baseline_accuracy']:.4f}")
    
    print("\nConfusion Matrix (Test):")
    print(np.array(test_metrics['confusion_matrix']))
    
    print("\n15 Worst Misclassifications (Test):")
    for e in test_errors:
        print(f"True: {e['true_label']}, Pred: {e['pred_label']}, Conf: {e['confidence']:.2f}")
        print(f"Text: {e['text']}\n")

if __name__ == "__main__":
    evaluate_models()
