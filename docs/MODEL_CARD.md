# SafeMail Model Card (v1)

## Model Details
- **Architecture**: Sentence Transformers (`paraphrase-multilingual-MiniLM-L12-v2`), Character N-Grams (TF-IDF), Handcrafted Features (urgency, URL properties, etc.) combined into a LightGBM Classifier. A separate Logistic Regression head is used to distinguish AI_GENERATED_SCAM.
- **Task**: 3-class classification (LEGITIMATE, TRADITIONAL_PHISHING, AI_GENERATED_SCAM) across 10 Indian languages.

## Training Data
- Hand-authored dataset containing 3315 samples in total, split by `template_group_id` to prevent leakage.
- Languages covered: English, Hindi, Tamil, Telugu, Malayalam, Kannada, Bengali, Marathi, Tanglish, Hinglish.

## Evaluation Results
### Test Set Performance
- **Accuracy**: 79.49% (95% CI: 75.38% - 83.59%)
- **Macro F1**: 79.47% (95% CI: 75.42% - 83.06%)

### Baseline Comparison
- A simple Length + URL baseline achieved 100.0% accuracy on the test set, indicating that the current dataset's classes are trivially separable by simple heuristics (e.g. all phishing messages have URLs and specific lengths, whereas legitimate ones are short chat messages). 
- *Warning*: This suggests the model's high performance is largely exploiting these trivial cues rather than deep semantic understanding, and the dataset requires further balancing of length and URL presence.

### Hard Test Set Performance
- **Accuracy**: 100.0%
- **Macro F1**: 100.0%
- Suspected leakage in hard_test (or just perfectly aligned trivial features).

### Feature Ablations (Test Accuracy)
- **Text Only**: 76.41%
- **Text + Handcrafted**: 100.0%
- **All Features**: 100.0%

### Calibration
- Expected Calibration Error (ECE): 0.169 (Test), 0.010 (Hard Test)
- False Positive Rate on urgent legitimate messages: 0.0%

## Limitations & Error Analysis
- The model frequently misclassifies simple, short greetings (e.g., "Good morning! Have a great day.", "सुप्रभात!") as `TRADITIONAL_PHISHING` when evaluated without trivial baseline cues, though the full feature stack relies heavily on URLs.
- High risk of spurious correlations due to dataset construction.
