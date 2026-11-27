from pathlib import Path
from urllib.parse import quote_plus

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Zomato Bangalore Analytics", layout="wide")

STAR_SCHEMA_DIR = Path(__file__).resolve().parents[2] / "data" / "star_schema"


@st.cache_data
def load_data() -> pd.DataFrame:
    """Load and join the Zomato star schema CSVs into an analytics DataFrame."""
    fact = pd.read_csv(STAR_SCHEMA_DIR / "fact_restaurant.csv", index_col=0)
    dim_restaurant = pd.read_csv(
        STAR_SCHEMA_DIR / "dim_restaurant.csv", dtype={"phone": "string"}
    )
    dim_location = pd.read_csv(STAR_SCHEMA_DIR / "dim_location.csv")
    dim_service_options = pd.read_csv(
        STAR_SCHEMA_DIR / "dim_service_options.csv",
        dtype={"online_order": "boolean", "book_table": "boolean"},
    )
    dim_listed_in_type = pd.read_csv(STAR_SCHEMA_DIR / "dim_listed_in_type.csv")
    dim_rest_type = pd.read_csv(STAR_SCHEMA_DIR / "dim_rest_type.csv")
    dim_cuisines = pd.read_csv(STAR_SCHEMA_DIR / "dim_cuisines.csv")
    dim_dish_liked = pd.read_csv(STAR_SCHEMA_DIR / "dim_dish_liked.csv")

    return (
        fact.merge(dim_restaurant, on="restaurant_sk", how="left")
        .merge(dim_location, on="location_sk", how="left")
        .merge(dim_service_options, on="service_opt_sk", how="left")
        .merge(dim_listed_in_type, on="listed_in_type_sk", how="left")
        .merge(dim_rest_type, on="rest_type_sk", how="left")
        .merge(dim_cuisines, on="cuisines_sk", how="left")
        .merge(dim_dish_liked, on="dish_liked_sk", how="left")
    )


def explode_top_counts(
    frame: pd.DataFrame, col: str, top_n: int = 15
) -> pd.DataFrame:
    """Split comma-separated values in `col` and return top_n counts and avg rating."""
    valid = frame[frame[col].notna() & (frame[col] != "Unknown")].copy()
    if valid.empty:
        return pd.DataFrame(columns=[col, "listings", "avg_rate"])

    valid[col] = valid[col].str.split(",")
    exploded = valid.explode(col)
    exploded[col] = exploded[col].str.strip()
    exploded = exploded[exploded[col] != ""]

    return (
        exploded.groupby(col, as_index=False)
        .agg(listings=("listing_sk", "count"), avg_rate=("rate", "mean"))
        .sort_values("listings", ascending=False)
        .head(top_n)
    )


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar filters and return the filtered DataFrame."""
    st.sidebar.header("Filters")

    selected_cities = st.sidebar.multiselect(
        "City Zone", sorted(df["listed_in_city"].dropna().unique())
    )
    loc_pool = (
        df[df["listed_in_city"].isin(selected_cities)]["location"]
        if selected_cities
        else df["location"]
    )
    selected_locations = st.sidebar.multiselect(
        "Location", sorted(loc_pool.dropna().unique())
    )
    selected_types = st.sidebar.multiselect(
        "Listing Type", sorted(df["listed_in_type"].dropna().unique())
    )

    online_only = st.sidebar.checkbox("Online Order Available Only")
    book_only = st.sidebar.checkbox("Table Booking Available Only")

    min_rate = st.sidebar.slider("Minimum Rating", 0.0, 5.0, 0.0, 0.1)

    max_cost_val = int(df["approx_cost_for_two"].dropna().max())
    cost_range = st.sidebar.slider(
        "Cost for Two (₹)", 0, max_cost_val, (0, max_cost_val), step=50
    )

    filtered = df.copy()
    if selected_cities:
        filtered = filtered[filtered["listed_in_city"].isin(selected_cities)]
    if selected_locations:
        filtered = filtered[filtered["location"].isin(selected_locations)]
    if selected_types:
        filtered = filtered[filtered["listed_in_type"].isin(selected_types)]
    if online_only:
        filtered = filtered[filtered["online_order"] == True]  # noqa: E712
    if book_only:
        filtered = filtered[filtered["book_table"] == True]  # noqa: E712
    if min_rate > 0:
        filtered = filtered[filtered["rate"].notna() & (filtered["rate"] >= min_rate)]
    if cost_range != (0, max_cost_val):
        filtered = filtered[
            filtered["approx_cost_for_two"].notna()
            & filtered["approx_cost_for_two"].between(cost_range[0], cost_range[1])
        ]

    return filtered


def main() -> None:
    df = load_data()
    filtered_df = apply_filters(df)

    st.title("Zomato Bangalore Restaurant Analytics")
    st.caption(
        f"Showing {len(filtered_df):,} of {len(df):,} restaurant listings from the star schema."
    )

    if filtered_df.empty:
        st.warning("No restaurants match the selected filters. Try widening your criteria.")
        return

    # KPI Row
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Listings", f"{len(filtered_df):,}")
    c2.metric("Unique Branches", f"{filtered_df['restaurant_sk'].nunique():,}")
    avg_rate = filtered_df["rate"].mean()
    c3.metric("Avg Rating", f"{avg_rate:.2f}" if pd.notna(avg_rate) else "N/A")
    med_cost = filtered_df["approx_cost_for_two"].median()
    c4.metric("Median Cost (for 2)", f"₹{med_cost:,.0f}" if pd.notna(med_cost) else "N/A")
    online_pct = (filtered_df["online_order"] == True).mean() * 100  # noqa: E712
    c5.metric("Online Order %", f"{online_pct:.1f}%")

    tab_overview, tab_food, tab_explorer = st.tabs(
        ["Locations & Services", "Cuisines & Dishes", "Cost & Explorer"]
    )

    with tab_overview:
        col_left, col_right = st.columns(2)

        with col_left:
            st.subheader("Top 15 Locations by Listings")
            top_locs = (
                filtered_df.groupby("location", as_index=False)
                .agg(listings=("listing_sk", "count"), avg_rate=("rate", "mean"))
                .sort_values("listings", ascending=False)
                .head(15)
            )
            st.bar_chart(top_locs.set_index("location")["listings"])

        with col_right:
            st.subheader("Listings by Dining / Listing Type")
            by_type = (
                filtered_df.groupby("listed_in_type", as_index=False)
                .agg(
                    listings=("listing_sk", "count"),
                    avg_rate=("rate", "mean"),
                    median_cost=("approx_cost_for_two", "median"),
                )
                .sort_values("listings", ascending=False)
            )
            st.bar_chart(by_type.set_index("listed_in_type")["listings"])

        st.subheader("Service Options Impact (Online Order & Table Booking)")
        service_summary = (
            filtered_df.groupby(["online_order", "book_table"], as_index=False)
            .agg(
                listings=("listing_sk", "count"),
                avg_rate=("rate", "mean"),
                avg_votes=("votes", "mean"),
                median_cost=("approx_cost_for_two", "median"),
            )
            .sort_values("listings", ascending=False)
        )
        st.dataframe(service_summary, width="stretch", hide_index=True)

    with tab_food:
        col_cuisines, col_dishes = st.columns(2)

        with col_cuisines:
            st.subheader("Top 15 Individual Cuisines")
            top_cuisines = explode_top_counts(filtered_df, "cuisines", top_n=15)
            if not top_cuisines.empty:
                st.bar_chart(top_cuisines.set_index("cuisines")["listings"])
                st.dataframe(top_cuisines, width="stretch", hide_index=True)
            else:
                st.info("No cuisine data available for current filters.")

        with col_dishes:
            st.subheader("Top 15 Most-Liked Dishes")
            top_dishes = explode_top_counts(filtered_df, "dish_liked", top_n=15)
            if not top_dishes.empty:
                st.bar_chart(top_dishes.set_index("dish_liked")["listings"])
                st.dataframe(top_dishes, width="stretch", hide_index=True)
            else:
                st.info("No dish data available for current filters.")

        st.subheader("Top 15 Restaurant Types")
        top_rest_types = explode_top_counts(filtered_df, "rest_type", top_n=15)
        if not top_rest_types.empty:
            st.bar_chart(top_rest_types.set_index("rest_type")["listings"])

    with tab_explorer:
        st.subheader("Cost for Two vs. Rating")
        scatter_df = filtered_df[
            filtered_df["rate"].notna() & filtered_df["approx_cost_for_two"].notna()
        ][["approx_cost_for_two", "rate", "book_table"]].copy()
        scatter_df["book_table"] = scatter_df["book_table"].astype(str)
        if not scatter_df.empty:
            st.scatter_chart(
                scatter_df,
                x="approx_cost_for_two",
                y="rate",
                color="book_table",
            )

        st.subheader("Restaurant Explorer")
        search_query = st.text_input("Search by restaurant name")
        explorer_df = filtered_df
        if search_query.strip():
            explorer_df = explorer_df[
                explorer_df["name"].str.contains(search_query.strip(), case=False, na=False)
            ]

        display_cols = [
            "name",
            "location",
            "listed_in_type",
            "cuisines",
            "rate",
            "votes",
            "approx_cost_for_two",
            "online_order",
            "book_table",
            "phone",
            "url",
        ]
        st.dataframe(
            explorer_df[display_cols].sort_values(
                by=["rate", "votes"], ascending=[False, False]
            ),
            width="stretch",
            hide_index=True,
            column_config={
                "url": st.column_config.LinkColumn("Zomato Link", display_text="Open"),
                "rate": st.column_config.NumberColumn("Rating", format="%.1f"),
                "approx_cost_for_two": st.column_config.NumberColumn(
                    "Cost for Two", format="₹%d"
                ),
            },
        )

        st.subheader("Locate Restaurant on Google Maps")
        map_branches = (
            explorer_df[
                ["restaurant_sk", "name", "address", "location", "phone", "rate", "cuisines", "approx_cost_for_two", "url"]
            ]
            .drop_duplicates(subset=["restaurant_sk"])
            .sort_values(by=["name", "location"])
            .reset_index(drop=True)
        )
        if not map_branches.empty:
            labels = [
                f"{row.name} — {row.location}"
                for row in map_branches.itertuples(index=False)
            ]
            selected_idx = st.selectbox(
                "Select a restaurant to view on Google Maps",
                options=range(len(labels)),
                format_func=lambda i: labels[i],
            )
            chosen = map_branches.iloc[selected_idx]
            query = quote_plus(f"{chosen['name']}, {chosen['address']}")
            embed_url = f"https://maps.google.com/maps?q={query}&output=embed"
            maps_link = f"https://www.google.com/maps/search/?api=1&query={query}"

            info_col, map_col = st.columns([1, 2])
            with info_col:
                st.markdown(f"**{chosen['name']}**")
                st.write(f"**Location:** {chosen['location']}")
                st.write(f"**Address:** {chosen['address']}")
                st.write(f"**Cuisines:** {chosen['cuisines']}")
                st.write(
                    f"**Rating:** {chosen['rate']:.1f}"
                    if pd.notna(chosen["rate"])
                    else "**Rating:** N/A"
                )
                st.write(
                    f"**Cost for Two:** ₹{int(chosen['approx_cost_for_two']):,}"
                    if pd.notna(chosen["approx_cost_for_two"])
                    else "**Cost for Two:** N/A"
                )
                if pd.notna(chosen["phone"]):
                    st.write(f"**Phone:** {chosen['phone']}")
                st.link_button("Open in Google Maps", maps_link)

            with map_col:
                components.iframe(embed_url, height=420)
        else:
            st.info("No restaurants match the current search/filter to show on the map.")


if __name__ == "__main__":
    main()
