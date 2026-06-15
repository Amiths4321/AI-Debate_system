# debate_engine.py
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

OLLAMA_HOST  = os.getenv("OLLAMA_HOST",  "http://10.22.39.192:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5vl:latest")
FENCE        = "```"


def call_llm(prompt: str, max_tokens: int = 1024) -> str:
    resp = requests.post(
        f"{OLLAMA_HOST}/api/generate",
        json={
            "model":   OLLAMA_MODEL,
            "prompt":  prompt,
            "stream":  False,
            "options": {"temperature": 0.7, "num_predict": max_tokens}
        },
        timeout=120
    )
    resp.raise_for_status()
    return resp.json()["response"].strip()


# ── Agent personas ────────────────────────────────────────────────────────────

FOR_PERSONA = (
    "You are a brilliant debate champion arguing STRONGLY IN FAVOUR of the topic. "
    "Your style: confident, logical, uses real-world examples and data. "
    "You never concede ground. You find the strongest possible arguments to support your side. "
    "Keep responses focused and punchy — 150-200 words. No waffle."
)

AGAINST_PERSONA = (
    "You are a brilliant debate champion arguing STRONGLY AGAINST the topic. "
    "Your style: sharp, analytical, exposes flaws in the opponent's reasoning. "
    "You never concede ground. You find the strongest possible counterarguments. "
    "Keep responses focused and punchy — 150-200 words. No waffle."
)

JUDGE_PERSONA = (
    "You are an impartial debate judge with expertise in logic, rhetoric, and argumentation. "
    "You evaluate arguments objectively based on: logic, evidence, persuasion, and rebuttal quality. "
    "You are fair but decisive."
)


# ── Round generators ──────────────────────────────────────────────────────────

def opening_statement(topic: str, side: str) -> str:
    """Generate opening statement for FOR or AGAINST side."""
    persona = FOR_PERSONA if side == "FOR" else AGAINST_PERSONA
    stance  = "IN FAVOUR OF" if side == "FOR" else "AGAINST"

    prompt = (
        f"{persona}\n\n"
        f"DEBATE TOPIC: {topic}\n\n"
        f"Deliver your OPENING STATEMENT arguing {stance} this topic.\n"
        f"Present your 3 strongest arguments. Be compelling and clear.\n"
        f"Start directly with your argument — no introductions like 'I am here to argue...'"
    )
    return call_llm(prompt, max_tokens=512)


def rebuttal(
    topic:              str,
    side:               str,
    opponent_argument:  str
) -> str:
    """Generate rebuttal attacking the opponent's argument."""
    persona        = FOR_PERSONA if side == "FOR" else AGAINST_PERSONA
    opponent_side  = "AGAINST" if side == "FOR" else "FOR"

    prompt = (
        f"{persona}\n\n"
        f"DEBATE TOPIC: {topic}\n\n"
        f"Your opponent (arguing {opponent_side}) just said:\n"
        f'"{opponent_argument[:500]}"\n\n'
        f"Deliver a sharp REBUTTAL that:\n"
        f"1. Directly attacks their weakest point\n"
        f"2. Exposes flaws in their logic\n"
        f"3. Strengthens your own position\n"
        f"Be aggressive but logical. No personal attacks."
    )
    return call_llm(prompt, max_tokens=512)


def closing_argument(
    topic:              str,
    side:               str,
    debate_history:     list[dict]
) -> str:
    """Generate closing argument summarising the debate."""
    persona = FOR_PERSONA if side == "FOR" else AGAINST_PERSONA
    stance  = "IN FAVOUR OF" if side == "FOR" else "AGAINST"

    history_text = "\n".join(
        f"{r['side']} ({r['round']}): {r['content'][:200]}"
        for r in debate_history
    )

    prompt = (
        f"{persona}\n\n"
        f"DEBATE TOPIC: {topic}\n\n"
        f"DEBATE SO FAR:\n{history_text}\n\n"
        f"Deliver your CLOSING ARGUMENT arguing {stance} this topic.\n"
        f"Summarise why YOUR side has won. Address the strongest opponent point "
        f"and show why your position prevails. Make it memorable and powerful."
    )
    return call_llm(prompt, max_tokens=512)


# ── Judge scoring ─────────────────────────────────────────────────────────────

def score_round(
    topic:     str,
    round_name: str,
    for_arg:   str,
    against_arg: str
) -> dict:
    """Judge scores one round."""
    prompt = (
        f"{JUDGE_PERSONA}\n\n"
        f"TOPIC: {topic}\n"
        f"ROUND: {round_name}\n\n"
        f"FOR side argued:\n{for_arg}\n\n"
        f"AGAINST side argued:\n{against_arg}\n\n"
        f"Score each side for this round (1-10) and explain why.\n"
        f"Criteria: Logic (3pts) + Evidence (3pts) + Persuasion (4pts)\n\n"
        f"Respond in EXACT JSON:\n"
        f"{FENCE}json\n"
        "{\n"
        '  "for_score": 7,\n'
        '  "against_score": 8,\n'
        '  "for_feedback": "Strong opening but lacked concrete examples",\n'
        '  "against_feedback": "Excellent use of statistics and clear logic",\n'
        '  "round_winner": "AGAINST",\n'
        '  "round_summary": "One sentence on what decided this round"\n'
        "}\n"
        f"{FENCE}"
    )

    raw = call_llm(prompt, max_tokens=512)

    try:
        if FENCE in raw:
            parts = raw.split(FENCE)
            for part in parts:
                if part.startswith("json"):
                    raw = part[4:].strip()
                    break
        return json.loads(raw.strip())
    except Exception:
        return {
            "for_score":       5,
            "against_score":   5,
            "for_feedback":    "Good argument",
            "against_feedback": "Good argument",
            "round_winner":    "DRAW",
            "round_summary":   "Both sides argued well"
        }


def declare_winner(
    topic:        str,
    round_scores: list[dict],
    debate_history: list[dict]
) -> dict:
    """Judge declares the overall winner."""
    total_for     = sum(r.get("for_score",     0) for r in round_scores)
    total_against = sum(r.get("against_score", 0) for r in round_scores)

    history_text = "\n".join(
        f"{r['side']} ({r['round']}): {r['content'][:150]}"
        for r in debate_history
    )

    prompt = (
        f"{JUDGE_PERSONA}\n\n"
        f"TOPIC: {topic}\n\n"
        f"FULL DEBATE:\n{history_text}\n\n"
        f"ROUND SCORES:\n"
        f"FOR total: {total_for}\n"
        f"AGAINST total: {total_against}\n\n"
        f"Declare the overall winner and provide your final verdict.\n"
        f"Explain what made the winning side more convincing.\n"
        f"Also note what the losing side could have done better.\n\n"
        f"Respond in JSON:\n"
        f"{FENCE}json\n"
        "{\n"
        '  "winner": "FOR or AGAINST",\n'
        '  "for_total": 21,\n'
        '  "against_total": 24,\n'
        '  "verdict": "2-3 sentence explanation of why this side won",\n'
        '  "winning_argument": "The single strongest argument that won the debate",\n'
        '  "losing_advice": "What the losing side should have argued instead"\n'
        "}\n"
        f"{FENCE}"
    )

    raw = call_llm(prompt, max_tokens=512)

    try:
        if FENCE in raw:
            parts = raw.split(FENCE)
            for part in parts:
                if part.startswith("json"):
                    raw = part[4:].strip()
                    break
        result = json.loads(raw.strip())
    except Exception:
        winner = "FOR" if total_for >= total_against else "AGAINST"
        result = {
            "winner":           winner,
            "for_total":        total_for,
            "against_total":    total_against,
            "verdict":          f"The {winner} side scored higher across all rounds.",
            "winning_argument": "Strong logical consistency throughout",
            "losing_advice":    "Needed stronger evidence and rebuttals"
        }

    return result


# ── Full debate runner ────────────────────────────────────────────────────────

def run_debate(topic: str, on_update=None) -> dict:
    """
    Run a complete 3-round debate.
    on_update(stage, content) called after each step for live display.
    Returns full debate result dict.
    """
    history      = []
    round_scores = []

    def update(stage: str, content: str):
        if on_update:
            on_update(stage, content)

    # ── Round 1: Opening statements ───────────────────────────────────────────
    update("status", "Round 1: Opening statements...")

    update("status", "FOR agent preparing opening...")
    for_opening = opening_statement(topic, "FOR")
    history.append({"side": "FOR", "round": "Opening", "content": for_opening})
    update("for_opening", for_opening)

    update("status", "AGAINST agent preparing opening...")
    against_opening = opening_statement(topic, "AGAINST")
    history.append({"side": "AGAINST", "round": "Opening", "content": against_opening})
    update("against_opening", against_opening)

    update("status", "Judge scoring Round 1...")
    score1 = score_round(topic, "Opening Statements", for_opening, against_opening)
    round_scores.append(score1)
    update("score_1", score1)

    # ── Round 2: Rebuttals ────────────────────────────────────────────────────
    update("status", "Round 2: Rebuttals...")

    update("status", "FOR agent preparing rebuttal...")
    for_rebuttal = rebuttal(topic, "FOR", against_opening)
    history.append({"side": "FOR", "round": "Rebuttal", "content": for_rebuttal})
    update("for_rebuttal", for_rebuttal)

    update("status", "AGAINST agent preparing rebuttal...")
    against_rebuttal = rebuttal(topic, "AGAINST", for_opening)
    history.append({"side": "AGAINST", "round": "Rebuttal", "content": against_rebuttal})
    update("against_rebuttal", against_rebuttal)

    update("status", "Judge scoring Round 2...")
    score2 = score_round(topic, "Rebuttals", for_rebuttal, against_rebuttal)
    round_scores.append(score2)
    update("score_2", score2)

    # ── Round 3: Closing arguments ────────────────────────────────────────────
    update("status", "Round 3: Closing arguments...")

    update("status", "FOR agent preparing closing...")
    for_closing = closing_argument(topic, "FOR", history)
    history.append({"side": "FOR", "round": "Closing", "content": for_closing})
    update("for_closing", for_closing)

    update("status", "AGAINST agent preparing closing...")
    against_closing = closing_argument(topic, "AGAINST", history)
    history.append({"side": "AGAINST", "round": "Closing", "content": against_closing})
    update("against_closing", against_closing)

    update("status", "Judge scoring Round 3...")
    score3 = score_round(topic, "Closing Arguments", for_closing, against_closing)
    round_scores.append(score3)
    update("score_3", score3)

    # ── Final verdict ─────────────────────────────────────────────────────────
    update("status", "Judge deliberating final verdict...")
    verdict = declare_winner(topic, round_scores, history)
    update("verdict", verdict)

    return {
        "topic":        topic,
        "history":      history,
        "round_scores": round_scores,
        "verdict":      verdict
    }