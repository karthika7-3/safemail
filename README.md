# SafeMail

SafeMail is a web application that detects scam and phishing messages using machine learning.

## Backend Setup

1. **Prerequisites**: Python 3.10+
2. **Setup Virtual Environment**:
   ```bash
   cd backend
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # Mac/Linux:
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables**:
   Copy `.env.example` to `.env` in the root folder and configure your secrets.

5. **Run Migrations**:
   ```bash
   alembic upgrade head
   ```

6. **Run Development Server**:
   ```bash
   uvicorn app.main:app --reload
   ```

7. **Run Tests**:
   ```bash
   pytest
   ```

## Frontend Setup

To be implemented in Phase 2.
