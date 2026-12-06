# REN-04 Nacelle Thermal Regulation

A Flask web application and analysis pipeline that studies how the nacelle temperature of a wind turbine
varies with ambient temperature and operating load, using real SCADA data.

**Author:** Elgin Matthew D. Soliva (TUPM-26-4154), Technological University of the Philippines – Manila

The study is descriptive. It reports associations in one turbine's normal operation and does not
claim cause and effect or detect faults.

## Dataset

- **Source:** CARE to Compare dataset (Fraunhofer IEE), Wind Farm A, file `0.csv`.
  Gück, Roelofs and Faulstich, *Data*, vol. 9, no. 12, p. 138, 2024, doi:10.3390/data9120138.
  Zenodo: https://doi.org/10.5281/zenodo.10958774
- **License:** Creative Commons Attribution-ShareAlike 4.0 (CC BY-SA 4.0).
- **Note:** the copy used here came from a Kaggle re-upload and may be an earlier release than the Zenodo version.
- **Anonymisation:** power is a fraction of rated power (not kW); timestamps are shifted by whole years,
  so the time of year is preserved but the calendar year is not real.

### Filter used

`asset_id == 0`, `train_test == "train"`, `status_type_id == 0`
(status 0 = normal operation without limitations, according to the dataset documentation).
All filter and column choices live in `analysis/config.py`.

## Features

- Sign up, sign in and sign out with hashed passwords and CSRF protection
- Protected dashboard with a **Run analysis** button (POST + CSRF, login required)
- Analysis pipeline: load, standardize, filter, clean, statistics (NumPy/SciPy), figures and animations
- 4 static graphs (Matplotlib) and 2 animations (Plotly), each with an interpretation
- Generated files are served only to signed-in users

## Project structure

```
app.py                 Flask application (routes, authentication, Run analysis)
forms.py, models.py    WTForms forms and the SQLAlchemy User model
analysis/              Analysis package (independent of Flask)
  config.py            Column names, filter, plausibility limits
  loader.py            Load and standardize data
  cleaning.py          Filter, duplicates, missing values, cleaning log
  stats.py             Descriptive statistics, correlations, load groups
  plots.py             Static graphs and Plotly animations
  report.py            Builds dashboard text from the saved results
  pipeline.py          run_pipeline(): runs all steps and writes outputs
templates/             HTML templates
static/css/            Stylesheets
data/                  Put 0.csv here (and cleaned_data.csv is written here)
outputs/               Generated tables, figures and animations (created by a run)
```

## Setup

1. Create and activate a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate          # Windows
   source venv/bin/activate       # macOS / Linux
   ```
2. Install the dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root with a secret key (never commit this file):
   ```
   SECRET_KEY=your-long-random-key
   ```
   Generate one with `python -c "import secrets; print(secrets.token_hex(32))"`.
   See `.env.example` for the format.
4. Put the dataset file `0.csv` in the `data/` folder.

## Run

Web application:

```
python app.py
```

Open http://127.0.0.1:5000, register, sign in, open the dashboard and click **Run analysis**.

Pipeline only (no web app):

```
python -m analysis.pipeline
```

Results are written to `outputs/tables/`, `outputs/static/` and `outputs/animations/`.
The animations load Plotly from the internet, so an internet connection is needed to view them.

## Limitations

- One turbine, one wind farm; results do not generalise to other turbines or sites.
- Correlation does not show cause. Consecutive 10-minute readings are strongly dependent, so
  significance tests that assume independent samples are not used.
- Temperature sensors report whole degrees.
- Status 0 does not by itself guarantee the turbine was generating power.

## Acknowledgment

Data: C. Gück, C. M. A. Roelofs and S. Faulstich, Fraunhofer IEE, CC BY-SA 4.0.