# Zomato Bangalore Data Pipeline & Analytics Dashboard

An end-to-end data cleaning, **Star Schema** modeling, and interactive **Streamlit** analytics project built on the [Kaggle Zomato Bangalore Restaurants dataset](https://www.kaggle.com/datasets/rajeshrampure/zomato-dataset/data).

---

## What We Are Doing

1. **Data Cleaning & Standardization** ([clean_and_handle_NaN.ipynb](src/notebooks/clean_and_handle_NaN.ipynb))
   - Loads the raw `zomato.csv` dataset (`51,717` rows).
   - Drops heavy unused columns (`reviews_list`, `menu_item`).
   - Cleans and casts `approx_cost_for_two` (`Int64`), `rate` (`float64`, handling `"NEW"` and `"-"`), `votes` (`Int64`), `phone` (regex normalization), and `online_order` / `book_table` (`boolean`).
   - Fills missing text attributes with `"Unknown"`, standardizes column names, and deduplicates listings down to **`20,955` unique records**.

2. **Star Schema Dimensional Modeling** ([build_star_schema.ipynb](src/notebooks/build_star_schema.ipynb))
   - Builds **7 dimension tables** with deterministic 1-based surrogate keys (`*_sk`):
     - `dim_restaurant` (`12,499` unique branches — `name`, `address`, `phone`, `url`)
     - `dim_location` (`417` rows — `location`, `listed_in_city`)
     - `dim_service_options` (`4` rows — `online_order`, `book_table`)
     - `dim_listed_in_type` (`7` rows — `listed_in_type`)
     - `dim_rest_type` (`94` rows — `rest_type`)
     - `dim_cuisines` (`2,635` rows — `cuisines`)
     - `dim_dish_liked` (`4,505` rows — `dish_liked`)
   - Builds **`fact_restaurant`** (`20,955` rows) linking all 7 surrogate keys to the numeric measures (`rate`, `votes`, `approx_cost_for_two`) and exports the star schema to `data/star_schema/`.

3. **Interactive Analytics Dashboard** ([app.py](src/zomato_data_pipeline/app.py))
   - Reads and caches the star schema CSVs with `@st.cache_data` and joins them in pandas.

---

## What the Dashboard Shows

- **Sidebar Filters:** City Zone, Location (scoped dynamically), Listing Type, Online Order Only, Table Booking Only, Minimum Rating, and Cost for Two (₹) range slider.
- **Top KPI Row:** Total Listings, Unique Branches, Average Rating, Median Cost for Two, and Online Order %.
- **Tab 1 — Locations & Services:** Top 15 Bangalore locations by listings, listings by dining/listing type, and service-options impact (`online_order` × `book_table` vs. average rating, votes, and cost).
- **Tab 2 — Cuisines & Dishes:** Splits comma-separated values to rank the true **Top 15 Individual Cuisines**, **Top 15 Most-Liked Dishes**, and **Top 15 Restaurant Types**.
- **Tab 3 — Cost, Map & Explorer:**
  - Cost for Two vs. Rating scatter plot (colored by table-booking availability).
  - Searchable Restaurant Explorer table with formatted ratings, costs, and Zomato links.
  - **Locate Restaurant on Google Maps:** Select any filtered restaurant branch to view its details and an interactive Google Maps embed.

---

## Screenshots

> Add your screenshots to `docs/screenshots/` and update the links below.

<!--
![Dashboard Overview](docs/screenshots/overview.png)
![Cuisines and Dishes](docs/screenshots/cuisines_dishes.png)
![Google Maps Restaurant Locator](docs/screenshots/google_maps_locator.png)
-->

---

## Project Structure

```text
zomato-data-pipeline/
├── data/
│   └── star_schema/                 # Exported fact & dimension CSVs
├── src/
│   ├── notebooks/
│   │   ├── clean_and_handle_NaN.ipynb
│   │   ├── build_star_schema.ipynb
│   │   └── zomato-dataset-pipeline.ipynb
│   └── zomato_data_pipeline/
│       ├── __init__.py
│       └── app.py                   # Streamlit dashboard
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## Project Setup & Running Locally

### Prerequisites
- Python `>=3.12`
- [`uv`](https://docs.astral.sh/uv/)

### 1. Clone & Install Dependencies
```bash
git clone https://github.com/Mayank-Python-Dev/Zomato-Data-Analytics.git
cd Zomato-Data-Analytics
uv sync
```

### 2. Run the Streamlit Dashboard
The star schema CSVs are already included in `data/star_schema/`, so you can launch the dashboard right away:
```bash
uv run streamlit run src/zomato_data_pipeline/app.py
```

### 3. (Optional) Re-run the Notebooks from Raw Data
1. Download `zomato.csv` from [Kaggle](https://www.kaggle.com/datasets/rajeshrampure/zomato-dataset/data) and place it at `data/zomato.csv`.
2. Run [clean_and_handle_NaN.ipynb](src/notebooks/clean_and_handle_NaN.ipynb) to generate `data/cleaned_zomato.csv`.
3. Run [build_star_schema.ipynb](src/notebooks/build_star_schema.ipynb) to regenerate `data/star_schema/*.csv`.
