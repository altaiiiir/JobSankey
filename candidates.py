import os

import pandas as pd
import streamlit as st

from storage import write_csv

CSV_FILE = "candidates.csv"
COLUMNS = ["Company", "Title", "Location", "Category", "Posted Date", "Salary", "Source", "URL", "Fit Score",
           "Notes", "Status"]
PAGE_SIZE = 25


def load():
    if not os.path.exists(CSV_FILE) or os.path.getsize(CSV_FILE) == 0:
        return pd.DataFrame(columns=COLUMNS)
    data = pd.read_csv(CSV_FILE, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return data.reindex(columns=data.columns.union(COLUMNS, sort=False), fill_value="")


def filter_candidates(data, category, search, status):
    mask = pd.Series(True, index=data.index)
    if category != "All":
        mask &= data["Category"] == category
    if search.strip():
        text = data["Company"] + " " + data["Title"]
        mask &= text.str.contains(search.strip(), case=False, regex=False)
    if status == "Open":
        mask &= ~data["Status"].isin(["Applied", "Dismissed"])
    elif status != "All":
        mask &= data["Status"] == status
    score = pd.to_numeric(data["Fit Score"], errors="coerce")
    return data.loc[score[mask].sort_values(ascending=False, kind="stable").index]


def set_status(candidate, status, on_apply=None):
    # Match on content rather than position: the file may have been regenerated since it was displayed
    data = load()
    matches = data.index[(data[COLUMNS] == pd.Series(candidate)[COLUMNS]).all(axis=1)]
    if matches.empty:
        st.toast("candidates.csv changed on disk. Check the refreshed list and try again.")
        return
    if on_apply:
        on_apply(f"{candidate['Company']} {candidate['Title']}".strip(), candidate["URL"])
    data.at[matches[0], "Status"] = status
    write_csv(data, CSV_FILE)


def render(on_apply):
    data = load()
    if data.empty:
        st.info(f"No candidates yet. Add rows to {CSV_FILE} with the columns: {', '.join(COLUMNS)}")
        return

    category_col, search_col, status_col = st.columns([2, 3, 2])
    category = category_col.selectbox("Category", ["All", *sorted(set(data["Category"]) - {""})])
    search = search_col.text_input("Search company or title")
    statuses = sorted(set(data["Status"]) - {""})
    status = status_col.selectbox("Status", ["Open", "All", *statuses],
                                  help="Open hides Applied and Dismissed candidates.")

    matches = filter_candidates(data, category, search, status)
    pages = max(1, -(-len(matches) // PAGE_SIZE))
    page = st.number_input(f"Page (of {pages})", 1, pages) if pages > 1 else 1
    st.caption(f"{len(matches)} of {len(data)} candidates, highest fit score first")

    widths = [2, 3, 3, 2, 1, 5]
    for col, title in zip(st.columns(widths), ["Company", "Title", "Details", "Status", "Fit", "Actions"]):
        col.caption(title)
    for index, row in matches.iloc[(page - 1) * PAGE_SIZE:page * PAGE_SIZE].iterrows():
        candidate = row.to_dict()
        row_id = f"{index}_{hash(str(candidate))}"
        company, title, details, state, fit, actions = st.columns(widths)
        # st.text keeps file contents literal (a salary's "$" would otherwise render as math)
        company.text(row["Company"])
        title.text(row["Title"])
        if row["Notes"]:
            title.caption("Notes", help=row["Notes"].replace("$", "\\$"))
        details.text("\n".join(filter(None, (row[c] for c in ["Location", "Category", "Salary", "Posted Date",
                                                              "Source"]))))
        state.text(row["Status"])
        fit.text(row["Fit Score"])
        buttons = actions.container(horizontal=True)
        if row["URL"].startswith(("http://", "https://")):
            buttons.link_button("Open", row["URL"])
        if row["Status"] != "Applied":
            buttons.button("Mark applied", key=f"apply_{row_id}", on_click=set_status,
                         args=(candidate, "Applied", on_apply))
            if row["Status"] != "Dismissed":
                buttons.button("Dismiss", key=f"dismiss_{row_id}", on_click=set_status,
                               args=(candidate, "Dismissed"))
