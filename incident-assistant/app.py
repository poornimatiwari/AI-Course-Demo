"""Incident assistant web app. Run: uv run streamlit run app.py"""
import os

import pandas as pd
import streamlit as st

import analysis
import assistant
import sample_data

st.set_page_config(page_title="Incident Assistant", layout="wide")
st.title("Incident Assistant")

upload = st.sidebar.file_uploader("ServiceNow export (.xlsx or .csv)", type=["xlsx", "csv"])
days = st.sidebar.slider("Analysis window (days)", 7, 90, 30)

try:
    if upload is None:
        raw = sample_data.build()
        st.sidebar.info("Showing fictional sample data.")
    elif upload.name.lower().endswith(".csv"):
        try:
            raw = pd.read_csv(upload)
        except UnicodeDecodeError:  # ServiceNow CSV exports are often not UTF-8
            upload.seek(0)
            raw = pd.read_csv(upload, encoding="cp1252")
    else:
        raw = pd.read_excel(upload)
    data = analysis.normalise(raw)
except Exception as error:  # show any bad-file problem to the user instead of a traceback
    st.error(f"Could not read the file: {error}")
    st.stop()

plain_http = os.getenv("QWEN_BASE_URL", "").startswith("http://")
# Real data is not sent over an unencrypted connection unless you switch it on.
use_ai = st.sidebar.toggle("Use AI answers (Qwen)", value=not (upload and plain_http),
                           key=f"ai-{upload.name if upload else 'sample'}")
if plain_http:
    st.sidebar.warning("The Qwen address is http://, so traffic is not encrypted. Do not send real ticket data.")

current, previous = analysis.periods(data, days)
st.caption(f"{len(current)} incidents in the {days} days up to {data['opened'].max():%d %b %Y}, "
           f"compared with the {days} days before.")

now, before = analysis.metrics(current), analysis.metrics(previous)
# (metric, whether a rise is bad)
shown = [("Incidents", True), ("Mean TTR (hours)", True), ("SLA met %", False),
         ("CSAT (1-5)", False), ("Reopened %", True)]
for column, (name, rise_is_bad) in zip(st.columns(len(shown)), shown):
    value, old = now[name], before[name]
    delta = None if value is None or old is None or previous.empty else round(value - old, 2)
    column.metric(name, "n/a" if value is None else value, delta,
                  delta_color="inverse" if rise_is_bad else "normal")

chat_tab, issues_tab, improve_tab = st.tabs(["Chat", "Recurring issues", "Improvements"])

with issues_tab:
    issues = analysis.recurring(data, days)
    if issues:
        st.dataframe(pd.DataFrame(issues), hide_index=True)
    else:
        st.info("No issue appeared three or more times in this window.")

with improve_tab:
    for text in analysis.suggestions(data, days) or ["Not enough data for suggestions."]:
        st.markdown(f"- {text}")

with chat_tab:
    st.write("Try: *How do I fix VPN disconnects?* or *How can we improve CSAT?*")
    history = st.session_state.setdefault("history", [])
    box = st.container()
    question = st.chat_input("Ask about your incidents")
    with box:
        for message in history:
            st.chat_message(message["role"]).markdown(message["content"])
        if question:
            st.chat_message("user").markdown(question)
            with st.spinner("Thinking..."):
                if use_ai:
                    try:
                        reply = assistant.answer(data, question, history, days)
                    except (Exception, SystemExit) as error:  # qwen.py exits on missing settings
                        reply = f"AI unavailable ({error}).\n\n" + assistant.offline_answer(data, question, days)
                else:
                    reply = assistant.offline_answer(data, question, days)
            st.chat_message("assistant").markdown(reply)
            history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
