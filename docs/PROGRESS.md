# SafeMail Progress

## Phase 1: Foundation (Completed)
- Created project folder structure for frontend, backend, ml, and docs.
- Initialized Python virtual environment for backend.
- Installed required backend dependencies (FastAPI, SQLAlchemy, Alembic, etc).
- Set up database models using SQLAlchemy 2, covering Users, Workspaces, Investigations, EmailAnalysis, etc.
- Configured Pydantic-based settings for environment variables.
- Created `config.py` handling SQLite by default and PostgreSQL if specified.
- Created `main.py` with `/api/health` endpoint, CORS middleware, and rate limiting setup.
- Initialized Alembic for migrations.
- Set up basic pytest test suite covering the `/api/health` endpoint.
- Prepared `.env.example` and basic `.env` with dummy values.
- Wrote README with installation instructions.

## Phase 2: Dataset (Completed)
- Regenerated `.env` file with real random secret keys and verified it is ignored by git.
- Set up automated Python scripts to build the dataset in `ml/data/`.
- Included public datasets like SMS Spam Collection via `download_public.py`.
- Wrote `generate_dataset.py` that procedurally creates varied legitimate messages, traditional phishing, and AI-generated scams across 10 different Indian languages and Tanglish/Hinglish.
- Included handwritten seeds for strict requirements (e.g., "Ungal bank account inniku block aagum. Immediate-ah verify pannunga.").
- Covered numerous scam types: KYC blocks, UPI refunds, electricity bills, customs parcels, etc.
- Covered hard negatives in the LEGITIMATE class like bank OTPs, alerts, and HR updates.
- Designed `generate_synthetic.py` script that hooks into the Gemini API (skipped execution gracefully if key not present, used seed data instead).
- Added `split_dataset.py` to handle splitting safely based on `template_group_id` to prevent data leakage across train, val, test, and hard_test.
- Achieved a total of 14,659 samples, successfully meeting the class minimums (>3000) and language minimums (>300).
- Validated these strict data distribution and quality requirements using a robust test suite (`ml/tests/test_dataset.py`), which all passed successfully!

## Phase 2B: Dataset Fixes (Completed)
- Regenerated dataset to fix the language representation. Tamil, Hindi, Telugu, Malayalam, Kannada, Bengali and Marathi are now legitimately generated in their native Unicode scripts.
- Tanglish and Hinglish are now correctly generated as romanized regional text mixed with English, verifying through script-checking tests.
- Scaled up the hand-authored base templates drastically across all 10 languages and 3 classes, resolving the lack of variation.
- Removed brand/URL mismatch intentionally outside of the strict requirements, ensuring all generated brand messages logically align with their simulated brand lookalike domains.
- Balanced classes correctly: `LEGITIMATE`, `TRADITIONAL_PHISHING`, and `AI_GENERATED_SCAM` each have ~3500-5000 samples, adhering strictly to the < 1.3x skew rule.
- Hardcoded rigorous Pytest suites (`test_dataset.py`) to validate these structural properties (Unicode ratios, brand alignments, distinct masked text ratios > 60%, no HTML entities, etc).
- Ensured Public datasets are fully stripped of markdown formatting and escaped HTML entities before merge.
- Regenerated training splits seamlessly and achieved 100% test success!
## Phase 2D: Write the dataset by hand (Completed)
- Deleted combinatorial grammar generators from Phase 2C.
- Hand-authored messages literally as file contents in batches of 40 lines across 30 files (10 languages x 3 classes) in `ml/data/authored/`.
- Merged the 30 JSONL files into dataset using `process_authored.py`, grouping by template ID to prevent leakage across train/val/test/hard_test splits.
- Passed data integrity tests, with distinct-masked ratio reaching >99%.
- Dataset has been compiled and is ready for Phase 3.

## Phase 3: Light model and evaluation (Completed)
- Extracted features in `ml/features.py` combining multilingual SBERT embeddings (`paraphrase-multilingual-MiniLM-L12-v2`), Char N-Grams, and handcrafted rules (threats/urgency, credential asks, URL heuristics, stylometry).
- Trained robust LightGBM multi-class model (with probability calibration via `CalibratedClassifierCV`) and a separate Logistic Regression head for AI-generated text separation in `ml/train_light.py`.
- Developed `ml/evaluate.py` calculating test/hard-test performance metrics, including macro F1, calibration (ECE), and generating 95% bootstrap confidence intervals.
- Found that the baseline model (Length+URL only) perfectly discriminates the current dataset splits because of differences in the authored dataset (phishing messages have URLs/varying lengths; legitimate messages are uniformly short text). Model Card warns of this artifact.
- Documented findings in `docs/MODEL_CARD.md`.
- Pipeline output artifacts successfully populated in `ml/artifacts/metrics.json` (Real Test Accuracy: 79.49%, F1: 79.47%).
