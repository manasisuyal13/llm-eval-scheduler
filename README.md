# ⏰ LLM Eval Scheduler

Automatically tests an AI model on a schedule and warns you if its answers get worse.

🔗 **[Try the live demo](https://llm-eval-scheduler.onrender.com/)** (first load can take a minute)

## ⚙️ How it works
1. Sends a set of test questions to the model
2. Checks each answer, by exact match or with a second AI model as judge
3. Saves the score, response time and cost
4. Shows an alert if the score is below 80% or drops by more than 10 points

## 📊 First result
| Model | Test questions | Score | Time per answer | Estimated cost |
|---|---|---|---|---|
| gpt-oss-20b | 5 | 100% | 0.54 s | $0.00094 |

## 🛠️ Built with
Python, FastAPI, SQLite, Groq API, Tkinter, pytest

## 🚀 Run it on your computer
You need Python and a free [Groq API key](https://console.groq.com/keys). In Windows PowerShell:

```powershell
pip install -r requirements.txt
$env:LLM_API_KEY="your-groq-key"
$env:ADMIN_TOKEN="choose-a-password"
python -m uvicorn web:app
```

Open http://127.0.0.1:8000 and add a job using your password.

## ✅ Run the tests
```powershell
pip install pytest
python -m pytest
```

## 📝 Good to know
- A desktop version for local jobs runs with `python main.py`
- `check_judge.py` compares the AI judge with your own labels in `evals/labels.csv`
- The live demo uses a free server, so its history resets after it sleeps
