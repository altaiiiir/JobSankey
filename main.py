import ast
import os
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import candidates
import profile_tab
from storage import write_csv

# Set the page layout to wide
st.set_page_config(page_title="Job Application Tracker", page_icon="📊", layout="wide")

# Constants
CSV_FILE = "job_applications.csv"
DEFAULT_STAGES = ["Applied", "Ghosted", "Phone Screen", "Tech Screen", "Final Round", "Offer", "Rejected", "Withdrawn"]
STAGE_COLORS = ["#6366F1", "#94A3B8", "#0EA5E9", "#14B8A6", "#F59E0B", "#22C55E", "#EF4444", "#A78BFA"]
PENDING_STAGE = "No update yet"  # Sankey-only node, never written to the CSV
PENDING_COLOR = "#475569"


class JobApplication:
    def __init__(self, row, stages):
        self.row = row  # Contains both index and row data
        self.stages = stages

    def render(self):
        # Extract row index and data
        index, row_data = self.row

        # Create an expander for each job application
        with st.expander(row_data["Name"], expanded=False):  # Keeps each expander collapsed by default
            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])

            # Display application name as a hyperlink if URL is provided
            if row_data["Application URL"]:
                name_link = f"[{row_data['Name']}]({row_data['Application URL']})"
            else:
                name_link = row_data["Name"]
            col1.markdown(name_link, unsafe_allow_html=True)

            # Display date (non-editable)
            col2.caption(row_data["Date"])

            # Streamlit keeps widget state by key, so the key must change when a different
            # application moves into this position (e.g. after a removal).
            row_id = f"{index}_{hash(str(row_data.to_dict()))}"

            col3.selectbox(
                "Stage",  # Accessible label for screen readers
                self.stages,
                index=self.stages.index(row_data["Stage"]),
                key=f"stage_{row_id}",
                label_visibility="collapsed",  # Hides the label visually
                on_change=JobApplicationTracker.change_stage,
                args=(index, f"stage_{row_id}"),
            )

            col4.button("X", key=f"remove_{row_id}", on_click=JobApplicationTracker.remove_application,
                        args=(index,))

            # Display stage history in timeline format
            stage_history = row_data.get("Stage History", [])
            timeline_text = " → ".join([f"{record['stage']} ({record['date']})" for record in stage_history])
            st.caption(timeline_text)


class SankeyDiagram:
    def __init__(self, data, stages):
        self.data = data
        self.stages = stages

    def render(self):
        if not self.data.empty:
            nodes = self.stages + [PENDING_STAGE]
            colors = STAGE_COLORS + [PENDING_COLOR]
            transition_counts = self.count_transitions(self.data["Stage History"], nodes)
            sources = [source for source, _ in transition_counts]
            targets = [target for _, target in transition_counts]

            # Render the Sankey diagram with full lifecycle data
            fig = go.Figure(go.Sankey(
                node=dict(
                    pad=24,
                    thickness=18,
                    line=dict(width=0),
                    label=nodes,
                    color=colors,
                    hovertemplate="%{label}<br>%{value} application(s)<extra></extra>"
                ),
                link=dict(
                    source=sources,
                    target=targets,
                    value=list(transition_counts.values()),
                    color=[self._with_alpha(colors[s], 0.35) for s in sources],
                    hovertemplate="%{source.label} → %{target.label}<br>%{value} application(s)<extra></extra>"
                )
            ))

            fig.update_layout(font_size=14, height=600, margin=dict(l=0, r=0, t=16, b=16))
            st.plotly_chart(fig, width="stretch")

    @staticmethod
    def count_transitions(histories, nodes):
        node_index = {name: i for i, name in enumerate(nodes)}
        counts = {}
        for history in histories:
            path = []
            for record in history:
                stage = record["stage"]
                if stage not in node_index:
                    continue
                # Returning to an earlier stage is a correction: drop the loop it closes
                if stage in path:
                    del path[path.index(stage):]
                path.append(stage)
            # Applications that have not moved would otherwise be missing from the diagram
            if path == ["Applied"]:
                path.append(PENDING_STAGE)
            for source, target in zip(path, path[1:]):
                key = (node_index[source], node_index[target])
                counts[key] = counts.get(key, 0) + 1
        return counts

    @staticmethod
    def _with_alpha(hex_color, alpha):
        r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
        return f"rgba({r}, {g}, {b}, {alpha})"


class JobApplicationTracker:
    @staticmethod
    def load_data():
        # Load existing data or create a new DataFrame
        if not os.path.exists(CSV_FILE):
            return pd.DataFrame(columns=["Name", "Application URL", "Date", "Stage", "Stage History"])
        data = pd.read_csv(CSV_FILE, keep_default_na=False)  # Blank URLs stay "", not NaN
        # Convert Stage History column from string to list if it's not empty
        data["Stage History"] = data["Stage History"].apply(
            lambda x: ast.literal_eval(x) if str(x).startswith("[") else [])
        return data

    @staticmethod
    def save_data(df):
        write_csv(df, CSV_FILE)

    @classmethod
    def add_application(cls, name, application_url, date, stage):
        # Add a new job application
        new_entry = pd.DataFrame({
            "Name": [name],
            "Application URL": [application_url if application_url else ""],
            "Date": [date.strftime("%Y-%m-%d")],
            "Stage": [stage],
            "Stage History": [[{"stage": stage, "date": date.strftime("%Y-%m-%d")}]]
        })
        cls.save_data(pd.concat([cls.load_data(), new_entry], ignore_index=True))

    @classmethod
    def change_stage(cls, index, widget_key):
        data = cls.load_data()
        new_stage = st.session_state[widget_key]
        data.at[index, "Stage"] = new_stage
        data.at[index, "Stage History"].append({"stage": new_stage, "date": datetime.today().strftime("%Y-%m-%d")})
        cls.save_data(data)

    @classmethod
    def remove_application(cls, index):
        cls.save_data(cls.load_data().drop(index=index))

    def render(self):
        st.title("Job Application Tracker")
        st.caption("Track every application and see how it moves through your pipeline.")

        # Arrange the input fields and button in a single row with multiple columns
        with st.container(border=True):
            col1, col2, col3, col4, col5 = st.columns([2, 2, 2, 2, 1])

        with col1:
            name = st.text_input("Application Name", placeholder="Application Name", label_visibility="collapsed")

        with col2:
            application_url = st.text_input("Application URL (optional)", placeholder="Application URL (optional)",
                                            label_visibility="collapsed")

        with col3:
            date = st.date_input("Date", value=datetime.today(), label_visibility="collapsed")

        with col4:
            stage = st.selectbox("Current Stage", DEFAULT_STAGES, index=0, label_visibility="collapsed")

        with col5:
            if st.button("Add Application"):
                if name.strip():
                    self.add_application(name, application_url, date, stage)
                    st.success("Application added!")
                else:
                    st.error("Please enter a name for the application.")

        data = self.load_data()

        # Summary metrics
        stage_counts = data["Stage"].value_counts()
        metric_cols = st.columns(4)
        metric_cols[0].metric("Total", len(data))
        for metric_col, stage_name in zip(metric_cols[1:], ["Offer", "Rejected", "Ghosted"]):
            metric_col.metric(stage_name, int(stage_counts.get(stage_name, 0)))

        applications_tab, flow_tab, candidates_tab, profile_pane = st.tabs(["Applications", "Flow", "Candidates", "Profile"])

        with applications_tab:
            if data.empty:
                st.info("No applications yet.")
            # Display job applications in rows of 4
            for start in range(0, len(data), 4):
                cols = st.columns(4)  # Create 4 columns per row
                for col, row in zip(cols, data.iloc[start:start + 4].iterrows()):
                    with col:  # Place each job application in a separate column
                        JobApplication(row, DEFAULT_STAGES).render()

        # Render the Sankey diagram if there are entries
        with flow_tab:
            SankeyDiagram(data, DEFAULT_STAGES).render()

        with candidates_tab:
            candidates.render(lambda name, url: self.add_application(name, url, datetime.today(), "Applied"))

        with profile_pane:
            profile_tab.render()


# Main execution
if __name__ == "__main__":
    JobApplicationTracker().render()
