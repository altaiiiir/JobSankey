# Job Application Tracker with Sankey Diagram

A web application built with Streamlit for tracking job applications and visualizing the progression of each application through different stages. This app features a Sankey diagram to illustrate the flow of applications across various stages, helping users analyze the outcomes and bottlenecks in their job search process.

![image](https://github.com/user-attachments/assets/a11b9fb1-aa67-4793-80d7-6e6420b4ba5d)

*Screenshot of the Job Application Tracker*

## Features

- **Add New Job Applications**: Quickly add a new job application with details like company name, application URL, date, and current stage.
- **Track Progression**: Monitor each application's movement through stages such as "Applied," "Phone Screen," "Tech Screen," the all too familiar "Ghosted," and more.
- **Sankey Diagram Visualization**: View a Sankey diagram that dynamically adjusts based on your application data, showing the flow between stages and highlighting the most common transitions.
- **Candidates**: Review jobs from an optional `candidates.csv`, filter them, and mark them applied or dismiss them. Nothing applies automatically.
- **Profile**: Save answers to common application questions, including your own, in a local `profile.json` (gitignored).
- **Responsive Layout**: The interface is responsive, displaying job applications in rows of four and adjusting the input form for a cleaner, compact look.

## Technologies Used

- **Python**
- **Streamlit** for the web interface
- **Pandas** for data manipulation
- **Plotly** for generating the Sankey diagram visualization

## Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yourusername/JobSankey.git
   cd JobSankey
2. Install the required packages:
   ```bash
   pip install -r requirements.txt
3. Run the Streamlit app using the provided batch script:
   ```bash
   run_streamlit.bat

## Usage
- Open the app in your browser (default: http://localhost:8501).
- Enter job application details in the form at the top.
- Click "Add Application" to save it to the tracker.
- Use the "Applications" tab to view each application's stage history by expanding its section.
- Check the summary metrics (Total, Offer, Rejected, Ghosted), then open the "Flow" tab to see the Sankey diagram of applications between stages.
- Optional: put a `candidates.csv` next to `job_applications.csv` with the columns `Company,Title,Location,Category,Posted Date,Salary,Source,URL,Fit Score,Notes,Status`. In the "Candidates" tab, "Mark applied" adds the job to your applications.

## Tests
```bash
pip install pytest
python -m pytest
```
