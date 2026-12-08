SafeMail: Multilingual Scam & Phishing Detector

SafeMail is a security-focused project that analyses suspicious messages (email, SMS and chat) and flags scam and phishing content, with a focus on Indian languages and code-mixed text such as Hinglish and Tanglish.

Status: In development. The dataset, model training pipeline and backend foundation are in place. The user-facing frontend is planned.

Why this project

Most scam-detection tools work well only for English. In India, scam messages are often written in regional languages or mix English with local languages, which makes them harder to catch. SafeMail is an attempt to handle that gap.

What is in this repository
Folder / file	What it contains
backend/	FastAPI backend with PostgreSQL models (SQLAlchemy), database migrations (Alembic) and API tests
ml/	Dataset preparation, feature extraction, model training and evaluation scripts
ml/data/	Authored and processed datasets and the scripts that build them
docs/	Model card (MODEL_CARD.md) and progress notes (PROGRESS.md)
docker-compose.yml	Container setup for local development
.env.example	Template for the environment variables the project needs
Machine learning pipeline
Languages covered: English, Hindi, Bengali, Tamil, Telugu, Kannada, Malayalam, Marathi, plus code-mixed Hinglish and Tanglish
Message categories: legitimate, traditional phishing, and AI-generated scams
Data: hand-authored examples, synthetic examples, and the public SMS Spam Collection dataset
Pipeline: dataset generation, train / validation / test split, feature extraction, model training, then evaluation, including a separate hard test set

Evaluation results, limitations and intended use are described in docs/MODEL_CARD.md.

Tech stack
Backend: Python, FastAPI, SQLAlchemy, Alembic, PostgreSQL
ML: Python, scikit-learn style pipeline, joblib
Dev tooling: Docker Compose, pytest
Planned frontend: React, TypeScript, Vite, Tailwind CSS
Setup
Clone the repository
bash
git clone https://github.com/karthika7-3/safemail.git
cd safemail
Copy the environment template and add your own values
bash
cp .env.example .env
Install the backend dependencies
bash
pip install -r backend/requirements.txt
Start the backend
bash
cd backend
uvicorn app.main:app --reload

Progress notes and known issues are tracked in docs/PROGRESS.md.

Current progress
[x] Multilingual dataset (authored, synthetic and public)
[x] Train / validation / test split and a hard test set
[x] Trained baseline model
[x] FastAPI backend with database models and migrations
[ ] Prediction endpoint connected to the trained model
[ ] React frontend
[ ] Deployment
Roadmap
Connect the trained model to the API
Build the web interface for pasting or uploading a suspicious message
Improve accuracy on code-mixed text
Deploy a public demo
Author

Karthika S, B.E. Cyber Security student GitHub: @karthika7-3
