# LocalMesh: Cross-Store Retail Rebalancing Engine

A Streamlit web app built for a hackathon. It helps independent neighborhood retailers identify inventory stockout risks and surplus capital, then simulate peer-to-peer stock transfers with nearby partner stores.

## Stack
- **Python 3.12**
- **Streamlit** — UI framework
- **pandas / numpy** — inventory calculations

## Running the app
The workflow is pre-configured. Hit **Run** or start the "Start application" workflow:

```
streamlit run app.py --server.port 5000 --server.address 0.0.0.0 --server.headless true
```

App is served on port 5000.

## Project structure
- `app.py` — main Streamlit app (UI, layout, page logic)
- `utils.py` — core functions: `load_default_data`, `process_inventory`, `convert_df_to_csv`, `highlight_critical`
- `requirements.txt` — Python dependencies
- `Mock Data Sheets - Mock Data.csv` — sample CSV for upload testing

## User preferences
- Keep existing project structure and stack.
