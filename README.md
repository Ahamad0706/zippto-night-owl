# Zippto Night Owl

Is midnight–4 AM delivery worth keeping? See `report.md`.

## Run
    pip install -r requirements.txt
    python clean.py      # cleans data, builds zippto.db
    python analysis.py   # 12 questions, unit economics, experiment
    python make_report.py
    streamlit run app.py
