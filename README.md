# Zippto Night Owl: do late-night orders make money?
Night orders made ₹-21.52 each since launch (day: ₹+97.17). The free-delivery lift faded to zero by week 8.

**Dashboard:** add your public link here

| Deliverable | Where |
|---|---|
| Report and CFO memo | [report.pdf](report.pdf) |
| 12 questions, PostgreSQL | [sql/postgres/](sql/postgres) |
| Answers with queries | [outputs/answers.md](outputs/answers.md) |
| Cleaning and validation notebook | [notebooks/](notebooks) |
| Power BI kit | [powerbi/BUILD_GUIDE.md](powerbi/BUILD_GUIDE.md) |
| Streamlit dashboard | [app.py](app.py) |

## Run
    pip install -r requirements.txt
    python -c "import gzip,shutil;shutil.copyfileobj(gzip.open('data/orders.csv.gz'),open('data/orders.csv','wb'))"
    createdb zippto
    psql -d zippto -f sql/postgres/01_load_clean.sql
    psql -d zippto -f sql/postgres/02_questions.sql
    psql -d zippto -f sql/postgres/03_powerbi_views.sql

    python build.py                               # same logic in DuckDB (no server); feeds the dashboard
    python experiment.py > outputs/experiment.txt
    jupyter notebook notebooks/01_cleaning_validation.ipynb   # needs: pip install jupyter
    streamlit run app.py
    python report.py                              # needs: pip install matplotlib reportlab; DejaVu fonts

Built with AI assistance (Claude); see section 7 of the report.
