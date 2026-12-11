# 🌾 Palay & Corns

Streamlit dashboard for the **Rice and Corn: Monthly Total Stocks Inventory by Sector** dataset (1980 to 2026).

## Run locally
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Push to GitHub, then create an app at https://share.streamlit.io with main file `app.py`.

## Structure
```
app.py
requirements.txt
data/rice_corn_stocks.csv
.streamlit/config.toml
```
