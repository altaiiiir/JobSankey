import json
import os

import streamlit as st

from storage import write_json

# Not named profile.py: that would shadow the standard library module
JSON_FILE = "profile.json"
STARTER_QUESTIONS = ["full_name", "email", "phone", "linkedin_url", "authorized_to_work_in_us",
                     "needs_visa_sponsorship", "notice_period", "desired_salary"]


def load():
    if not os.path.exists(JSON_FILE) or os.path.getsize(JSON_FILE) == 0:
        return {}
    with open(JSON_FILE, encoding="utf-8-sig") as file:
        data = json.load(file)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object of question/answer pairs")
    return data


def label(question):
    text = question if " " in question else question.replace("_", " ").capitalize()
    return text.replace("$", "\\$")


def save(widget_keys):
    data = load()
    question = st.session_state["new_question"].strip()
    if question in data or question in widget_keys:
        st.toast("That question already exists. Edit its answer above.")
        return
    data.update({q: st.session_state[key] for q, key in widget_keys.items()})
    if question:
        data[question] = st.session_state["new_answer"]
        st.session_state["new_question"] = st.session_state["new_answer"] = ""
    write_json(data, JSON_FILE)
    st.toast("Profile saved.")


def render():
    try:
        data = load()
    except ValueError as error:
        st.error(f"Could not read {JSON_FILE}, so it was left untouched: {error}")
        return

    answers = data or dict.fromkeys(STARTER_QUESTIONS, "")
    st.caption(f"Saved answers to common application questions, stored only in {JSON_FILE} on this machine.")
    with st.form("profile"):
        widget_keys = {}
        for question, answer in answers.items():
            if not isinstance(answer, str):
                continue  # Only text answers are editable; anything else is preserved on save
            widget_keys[question] = f"profile_{question}_{hash(answer)}"
            st.text_input(label(question), value=answer, key=widget_keys[question])
        st.subheader("Add a question")
        st.text_input("Question", key="new_question")
        st.text_input("Answer", key="new_answer")
        st.form_submit_button("Save profile", type="primary", on_click=save, args=(widget_keys,))
