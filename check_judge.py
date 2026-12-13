"""Compare the judge model with your own labels.

Fill evals/labels.csv with real answers and your pass/fail labels, then run:
    python check_judge.py
"""
import csv

from jobs.llm_eval import EVAL_DIR, judge, judge_model


def agreement(human, model):
    """Returns (share that match, Cohen's kappa)."""
    n = len(human)
    observed = sum(h == m for h, m in zip(human, model)) / n
    p_human, p_model = sum(human) / n, sum(model) / n
    by_chance = p_human * p_model + (1 - p_human) * (1 - p_model)
    kappa = (observed - by_chance) / (1 - by_chance) if by_chance < 1 else float("nan")
    return observed, kappa


def main():
    human, model = [], []
    with open(EVAL_DIR / "labels.csv", newline="", encoding="utf-8") as file:
        for item in csv.DictReader(file):
            label = item["human"].strip().lower()
            if label not in ("pass", "fail"):
                raise SystemExit(f"Label must be pass or fail, not {label!r}")
            verdict, _ = judge(item["question"], item["rubric"], item["answer"])
            human.append(label == "pass")
            model.append(verdict)
            if verdict != human[-1]:
                print(f"Disagreement: {item['question']} | {item['answer'][:60]}")
    observed, kappa = agreement(human, model)
    print(f"{judge_model()}: {len(human)} items, agreement {observed:.0%}, kappa {kappa:.2f}")


if __name__ == "__main__":
    main()
