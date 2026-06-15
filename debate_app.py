# debate_app.py
# streamlit run debate_app.py

import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
from debate_engine import run_debate
from debate_store  import init_db, save_debate, get_past_debates, get_debate

init_db()

st.set_page_config(
    page_title = "AI Debate Arena",
    page_icon  = "⚔️",
    layout     = "wide"
)

# ── Session state ─────────────────────────────────────────────────────────────
if "result"   not in st.session_state: st.session_state.result   = None
if "running"  not in st.session_state: st.session_state.running  = False
if "updates"  not in st.session_state: st.session_state.updates  = []

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚔️ AI Debate Arena")
    st.caption("Two AI agents · Three rounds · One winner")

    st.divider()

    past = get_past_debates()
    if past:
        st.markdown("**Past debates**")
        for d in past:
            winner_icon = "🟢" if d["winner"] == "FOR" else "🔴"
            if st.button(
                f"{winner_icon} {d['topic'][:30]}",
                key              = f"past_{d['id']}",
                use_container_width = True
            ):
                full = get_debate(d["id"])
                st.session_state.result = full.get("result")
                st.rerun()

# ── Main ──────────────────────────────────────────────────────────────────────
st.title("⚔️ AI Debate Arena")
st.caption("Enter any topic — two AI agents argue opposite sides — a judge scores every round")

# ── Topic input ───────────────────────────────────────────────────────────────
sample_topics = [
    "AI will take more jobs than it creates",
    "Remote work is better than office work",
    "Social media does more harm than good",
    "India should switch to a 4-day work week",
    "Nuclear energy is the future of clean power",
    "Cryptocurrency will replace traditional banking",
    "Space exploration is a waste of money",
    "Coding skills will become irrelevant with AI",
]

st.markdown("**Quick topics:**")
cols = st.columns(4)
for i, topic in enumerate(sample_topics):
    if cols[i % 4].button(topic, key=f"topic_{i}", use_container_width=True):
        st.session_state["selected_topic"] = topic

topic = st.text_input(
    "Debate topic:",
    value       = st.session_state.pop("selected_topic", ""),
    placeholder = "e.g. AI will take more jobs than it creates"
)

col1, col2 = st.columns([1, 4])
with col1:
    start_btn = st.button(
        "Start debate",
        type                = "primary",
        use_container_width = True,
        disabled            = not topic
    )

# ── Run debate ────────────────────────────────────────────────────────────────
if start_btn and topic:
    st.session_state.result  = None
    st.session_state.updates = []

    st.divider()
    st.subheader(f"🎯 Topic: *{topic}*")

    # Live containers
    status_box   = st.empty()
    progress_bar = st.progress(0)

    col_for, col_against = st.columns(2)

    with col_for:
        st.markdown("### 🟢 FOR")
        for_open_box   = st.empty()
        for_rebut_box  = st.empty()
        for_close_box  = st.empty()

    with col_against:
        st.markdown("### 🔴 AGAINST")
        ag_open_box    = st.empty()
        ag_rebut_box   = st.empty()
        ag_close_box   = st.empty()

    score_col1, score_col2, score_col3 = st.columns(3)
    score_box1 = score_col1.empty()
    score_box2 = score_col2.empty()
    score_box3 = score_col3.empty()

    verdict_box = st.empty()

    progress_steps = {
        "for_opening":   10,
        "against_opening": 20,
        "score_1":       30,
        "for_rebuttal":  45,
        "against_rebuttal": 55,
        "score_2":       65,
        "for_closing":   75,
        "against_closing": 85,
        "score_3":       90,
        "verdict":       100,
    }

    def on_update(stage: str, content):
        if stage == "status":
            status_box.info(f"⏳ {content}")
            return

        progress_bar.progress(progress_steps.get(stage, 0))

        if stage == "for_opening":
            for_open_box.markdown(
                f"**Round 1 — Opening:**\n\n{content}"
            )
        elif stage == "against_opening":
            ag_open_box.markdown(
                f"**Round 1 — Opening:**\n\n{content}"
            )
        elif stage == "score_1":
            score_box1.markdown(
                f"**⚖️ Round 1 Score**\n\n"
                f"🟢 FOR: **{content['for_score']}/10**\n\n"
                f"🔴 AGAINST: **{content['against_score']}/10**\n\n"
                f"Winner: **{content['round_winner']}**\n\n"
                f"_{content['round_summary']}_"
            )
        elif stage == "for_rebuttal":
            for_rebut_box.markdown(
                f"**Round 2 — Rebuttal:**\n\n{content}"
            )
        elif stage == "against_rebuttal":
            ag_rebut_box.markdown(
                f"**Round 2 — Rebuttal:**\n\n{content}"
            )
        elif stage == "score_2":
            score_box2.markdown(
                f"**⚖️ Round 2 Score**\n\n"
                f"🟢 FOR: **{content['for_score']}/10**\n\n"
                f"🔴 AGAINST: **{content['against_score']}/10**\n\n"
                f"Winner: **{content['round_winner']}**\n\n"
                f"_{content['round_summary']}_"
            )
        elif stage == "for_closing":
            for_close_box.markdown(
                f"**Round 3 — Closing:**\n\n{content}"
            )
        elif stage == "against_closing":
            ag_close_box.markdown(
                f"**Round 3 — Closing:**\n\n{content}"
            )
        elif stage == "score_3":
            score_box3.markdown(
                f"**⚖️ Round 3 Score**\n\n"
                f"🟢 FOR: **{content['for_score']}/10**\n\n"
                f"🔴 AGAINST: **{content['against_score']}/10**\n\n"
                f"Winner: **{content['round_winner']}**\n\n"
                f"_{content['round_summary']}_"
            )
        elif stage == "verdict":
            winner      = content.get("winner", "")
            winner_icon = "🟢" if winner == "FOR" else "🔴"
            verdict_box.success(
                f"## {winner_icon} WINNER: {winner}\n\n"
                f"**Final scores:** 🟢 FOR {content['for_total']} — "
                f"🔴 AGAINST {content['against_total']}\n\n"
                f"**Verdict:** {content['verdict']}\n\n"
                f"**Winning argument:** _{content['winning_argument']}_\n\n"
                f"**Advice to loser:** _{content['losing_advice']}_"
            )

    with st.spinner("Debate in progress... (~3-5 minutes)"):
        result = run_debate(topic, on_update=on_update)

    status_box.success("✅ Debate complete!")
    progress_bar.progress(100)

    st.session_state.result = result
    save_debate(topic, result)

# ── Show saved result ─────────────────────────────────────────────────────────
elif st.session_state.result and not start_btn:
    result = st.session_state.result
    topic  = result.get("topic", "")

    st.divider()
    st.subheader(f"🎯 Topic: *{topic}*")

    verdict = result.get("verdict", {})
    winner  = verdict.get("winner", "")
    winner_icon = "🟢" if winner == "FOR" else "🔴"

    st.success(
        f"## {winner_icon} WINNER: {winner}\n\n"
        f"**Final scores:** 🟢 FOR {verdict.get('for_total', 0)} — "
        f"🔴 AGAINST {verdict.get('against_total', 0)}\n\n"
        f"**Verdict:** {verdict.get('verdict', '')}"
    )

    st.divider()

    col_for, col_against = st.columns(2)
    history = result.get("history", [])

    for_args     = [h for h in history if h["side"] == "FOR"]
    against_args = [h for h in history if h["side"] == "AGAINST"]

    with col_for:
        st.markdown("### 🟢 FOR")
        for arg in for_args:
            with st.expander(f"Round: {arg['round']}"):
                st.markdown(arg["content"])

    with col_against:
        st.markdown("### 🔴 AGAINST")
        for arg in against_args:
            with st.expander(f"Round: {arg['round']}"):
                st.markdown(arg["content"])

    # Round scores
    st.divider()
    st.subheader("⚖️ Round scores")
    scores = result.get("round_scores", [])
    round_names = ["Opening", "Rebuttal", "Closing"]
    cols = st.columns(len(scores))
    for col, score, name in zip(cols, scores, round_names):
        col.markdown(f"**{name}**")
        col.metric("🟢 FOR",     f"{score.get('for_score', 0)}/10")
        col.metric("🔴 AGAINST", f"{score.get('against_score', 0)}/10")
        col.caption(f"Winner: **{score.get('round_winner', '')}**")
        col.caption(score.get("round_summary", ""))

else:
    # Home screen
    st.markdown("""
Two AI agents argue any topic you give them — three rounds, one winner.

**How it works:**
- 🟢 **FOR agent** builds the strongest case in favour
- 🔴 **AGAINST agent** attacks and counters
- ⚖️ **Judge AI** scores each round on logic, evidence, and persuasion
- 3 rounds: Opening → Rebuttal → Closing
- Final verdict with winner, score, and analysis

**Takes 3-5 minutes per debate.**
    """)