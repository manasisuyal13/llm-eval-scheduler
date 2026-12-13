# LLM Eval Scheduler

A job scheduler that tests a language model on a schedule. It scores the answers,
tracks score, response time and cost, and flags a drop in quality.

## Features
- Interval, daily and weekly jobs, with retries and exponential backoff
- Exact-match scoring, plus an LLM judge for open answers
- Alert when the score is below 80% or falls by more than 10 points
- Web dashboard (FastAPI) and a desktop app (Tkinter) for local jobs
- `check_judge.py` compares the judge with human labels

## Run the web dashboard (Windows PowerShell)
    pip install -r requirements.txt
    $env:LLM_API_KEY="your-groq-key"
    $env:ADMIN_TOKEN="a-long-password"
    uvicorn web:app

Open http://127.0.0.1:8000

## Run the desktop app
    python main.py

## Tests
    pip install pytest
    pytest

## Check the judge
Put real answers and your own pass/fail labels in `evals/labels.csv`, then set
`LLM_API_KEY` and run `python check_judge.py`.

## Put it online (Render)
1. Push this folder to GitHub.
2. In Render choose New, then Blueprint, and pick the repository.
3. Enter `LLM_API_KEY` and `ADMIN_TOKEN` when asked.

On the free plan the app sleeps after 15 minutes without visitors and loses its history.

## Results
Add your own: number of test cases, model score, judge agreement and kappa.
