# CareerMatch — AI-Powered Job Recommendation & Resume Analyzer

A beginner-friendly Python Full Stack project using HTML, CSS, Bootstrap, JavaScript, FastAPI and SQL. It extracts skills from a text-based PDF resume, compares them with job requirements, recommends roles and highlights missing skills.

## 1. Requirements
- Python 3.10 or newer
- VS Code
- A modern browser
- MySQL Server (optional; SQLite works by default)

## 2. Run the backend (Windows)

Open Command Prompt or the VS Code terminal:

```bat
cd ai_job_recommendation_system\backend
py -m venv venv
venv\Scripts\activate
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload
```

The API runs at `http://127.0.0.1:8000`.
Interactive API documentation: `http://127.0.0.1:8000/docs`.

If `py` does not work, try `python` instead. If your Windows security policy blocks package executables, use `python -m pip` and `python -m uvicorn`.

## 3. Run the frontend
Open `frontend/index.html` in your browser. Keep the backend terminal running.

## 4. MySQL setup (optional)
1. Open MySQL Workbench or the MySQL command line.
2. Run:

```sql
CREATE DATABASE job_recommender;
```

3. Set the environment variable before starting FastAPI (replace YOUR_PASSWORD):

```bat
set DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/job_recommender
py -m uvicorn main:app --reload
```

If `DATABASE_URL` is not set, the app uses a local SQLite database automatically.

## 5. How to test
1. Register with your name, email and a password of at least 6 characters.
2. Log in.
3. Upload a text-based PDF resume (maximum 5 MB).
4. View detected skills.
5. Click **Find my matches** to see match percentages and missing skills.

## 6. Add a job through the API
Open `http://127.0.0.1:8000/docs`, choose `POST /jobs`, click **Try it out**, and send:

```json
{
  "title": "Junior Python Developer",
  "description": "Entry-level Python and database role.",
  "skills": ["python", "sql", "git", "fastapi"]
}
```

## Important project notes
- This is an educational prototype, not a production recruitment platform.
- The current analyzer uses a keyword-based skill extractor (a simple NLP-style baseline), not a trained AI model.
- Passwords are hashed for this demo, but production apps should use a modern password hashing algorithm, HTTPS, proper authentication tokens, rate limiting and stronger file validation.
- Only upload resumes you have permission to process. Resume text is stored in the local database.
