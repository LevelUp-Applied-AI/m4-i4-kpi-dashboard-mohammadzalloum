"""Integration 4 — KPI Dashboard: Amman Digital Market Analytics

Extract data from PostgreSQL, compute KPIs, run statistical tests,
and create visualizations for the executive summary.

Usage:
    python analysis.py
"""
import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from sqlalchemy import create_engine


def connect_db():
    """Create a SQLAlchemy engine connected to the amman_market database.

    Returns:
        engine: SQLAlchemy engine instance

    Notes:
        Use DATABASE_URL environment variable if set, otherwise default to:
        postgresql://postgres:postgres@localhost:5432/amman_market
    """
    # TODO: Create and return a SQLAlchemy engine using DATABASE_URL or a default



    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5432/amman_market"
    )
    engine = create_engine(database_url)
    return engine        


def extract_data(engine):
    """Extract all required tables from the database into DataFrames.

    Args:
        engine: SQLAlchemy engine connected to amman_market

    Returns:
        dict: mapping of table names to DataFrames
              (e.g., {"customers": df, "products": df, "orders": df, "order_items": df})
    """
    # TODO: Query each table and return a dictionary of DataFrames

    customers = pd.read_sql("SELECT * FROM customers", engine)
    products = pd.read_sql("SELECT * FROM products", engine)
    orders = pd.read_sql("SELECT * FROM orders", engine)
    order_items = pd.read_sql("SELECT * FROM order_items", engine)

    orders = orders[orders["status"] != "cancelled"].copy()
    order_items = order_items[order_items["quantity"] <= 100].copy()

    if "registration_date" in customers.columns:
        customers["registration_date"] = pd.to_datetime(customers["registration_date"])

    if "order_date" in orders.columns:
        orders["order_date"] = pd.to_datetime(orders["order_date"])

    return {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
    }


def prepare_merged_data(data_dict):
    """Merge cleaned tables into one analysis-ready DataFrame."""
    customers = data_dict["customers"].copy()
    products = data_dict["products"].copy()
    orders = data_dict["orders"].copy()
    order_items = data_dict["order_items"].copy()

    merged = orders.merge(order_items, on="order_id", how="inner")
    merged = merged.merge(products, on="product_id", how="left")
    merged = merged.merge(customers, on="customer_id", how="left")

    merged["line_revenue"] = merged["quantity"] * merged["unit_price"]

    return merged


def compute_kpis(data_dict):
    """Compute the 5 KPIs defined in kpi_framework.md.

    Args:
        data_dict: dict of DataFrames from extract_data()

    Returns:
        dict: mapping of KPI names to their computed values (or DataFrames
              for time-series / cohort KPIs)

    Notes:
        At least 2 KPIs should be time-based and 1 should be cohort-based.
    """
    merged = prepare_merged_data(data_dict)
    orders = data_dict["orders"].copy()

    # ---------------------------
    # KPI 1: Monthly Revenue Trend
    # ---------------------------
    merged["order_month"] = merged["order_date"].dt.to_period("M").astype(str)

    monthly_revenue = (
        merged.groupby("order_month", as_index=False)["line_revenue"]
        .sum()
        .rename(columns={"line_revenue": "monthly_revenue"})
        .sort_values("order_month")
    )

    # -----------------------------------
    # KPI 2: Monthly Revenue Growth Rate
    # -----------------------------------
    monthly_revenue_growth = monthly_revenue.copy()
    monthly_revenue_growth["prev_month_revenue"] = monthly_revenue_growth["monthly_revenue"].shift(1)
    monthly_revenue_growth["growth_rate_pct"] = (
        (monthly_revenue_growth["monthly_revenue"] - monthly_revenue_growth["prev_month_revenue"])
        / monthly_revenue_growth["prev_month_revenue"]
    ) * 100

    # --------------------------
    # KPI 3: Weekly Order Volume
    # --------------------------
    orders["week_start"] = orders["order_date"].dt.to_period("W").apply(lambda r: r.start_time)

    weekly_order_volume = (
        orders.groupby("week_start", as_index=False)["order_id"]
        .nunique()
        .rename(columns={"order_id": "weekly_order_count"})
        .sort_values("week_start")
    )

    # -----------------------
    # KPI 4: Revenue by City
    # -----------------------
    revenue_by_city = (
        merged.dropna(subset=["city"])
        .groupby("city", as_index=False)["line_revenue"]
        .sum()
        .rename(columns={"line_revenue": "city_revenue"})
        .sort_values("city_revenue", ascending=False)
    )

    # --------------------------------------
    # KPI 5: Average Order Value by Category
    # --------------------------------------
    order_category_revenue = (
        merged.groupby(["order_id", "category"], as_index=False)["line_revenue"]
        .sum()
        .rename(columns={"line_revenue": "order_category_value"})
    )

    average_order_value_by_category = (
        order_category_revenue.groupby("category", as_index=False)["order_category_value"]
        .mean()
        .rename(columns={"order_category_value": "avg_order_value"})
        .sort_values("avg_order_value", ascending=False)
    )

    return {
        "monthly_revenue_trend": monthly_revenue,
        "monthly_revenue_growth_rate": monthly_revenue_growth,
        "weekly_order_volume": weekly_order_volume,
        "revenue_by_city": revenue_by_city,
        "average_order_value_by_category": average_order_value_by_category,
    }


def calculate_cohens_d(group1, group2):
    """Calculate Cohen's d for two independent samples."""
    group1 = np.array(group1, dtype=float)
    group2 = np.array(group2, dtype=float)

    group1 = group1[~np.isnan(group1)]
    group2 = group2[~np.isnan(group2)]

    n1 = len(group1)
    n2 = len(group2)

    if n1 < 2 or n2 < 2:
        return np.nan

    s1 = np.std(group1, ddof=1)
    s2 = np.std(group2, ddof=1)

    pooled_std = np.sqrt(
        (((n1 - 1) * (s1 ** 2)) + ((n2 - 1) * (s2 ** 2))) / (n1 + n2 - 2)
    )

    if pooled_std == 0:
        return 0.0

    return (np.mean(group1) - np.mean(group2)) / pooled_std


def calculate_cramers_v(chi2, contingency_table):
    """Calculate Cramer's V from a chi-square test result."""
    n = contingency_table.to_numpy().sum()
    rows, cols = contingency_table.shape

    if n == 0 or min(rows - 1, cols - 1) == 0:
        return np.nan

    return np.sqrt(chi2 / (n * min(rows - 1, cols - 1)))


def run_statistical_tests(data_dict):
    """Run hypothesis tests to validate patterns in the data.

    Args:
        data_dict: dict of DataFrames from extract_data()

    Returns:
        dict: mapping of test names to results (test statistic, p-value,
              interpretation)

    Notes:
        Run at least one test. Consider:
        - Does average order value differ across product categories?
        - Is there a significant trend in monthly revenue?
        - Do customer cities differ in purchasing behavior?
    """
    merged = prepare_merged_data(data_dict)

    results = {}

    # ---------------------------------------------------------
    # Test 1: t-test on average order value between top 2 cities
    # ---------------------------------------------------------
    order_totals = (
        merged.dropna(subset=["city"])
        .groupby(["order_id", "city"], as_index=False)["line_revenue"]
        .sum()
        .rename(columns={"line_revenue": "order_total"})
    )

    city_order_counts = (
        order_totals.groupby("city")["order_id"]
        .nunique()
        .sort_values(ascending=False)
    )

    top_two_cities = city_order_counts.head(2).index.tolist()

    if len(top_two_cities) == 2:
        city_1, city_2 = top_two_cities

        group1 = order_totals.loc[order_totals["city"] == city_1, "order_total"]
        group2 = order_totals.loc[order_totals["city"] == city_2, "order_total"]

        t_stat, p_value = stats.ttest_ind(group1, group2, equal_var=False, nan_policy="omit")
        effect_size = calculate_cohens_d(group1, group2)

        if p_value < 0.05:
            interpretation = (
                f"Reject H0: average order value differs significantly between {city_1} and {city_2}."
            )
        else:
            interpretation = (
                f"Fail to reject H0: no statistically significant difference in average order value "
                f"was found between {city_1} and {city_2}."
            )

        results["city_aov_ttest"] = {
            "kpi_related": "revenue_by_city",
            "hypothesis_null": f"The mean order value is the same in {city_1} and {city_2}.",
            "hypothesis_alternative": f"The mean order value differs between {city_1} and {city_2}.",
            "test_used": "Independent samples t-test (Welch's t-test)",
            "why_this_test": "Used to compare the means of two independent city groups.",
            "group_1": city_1,
            "group_2": city_2,
            "group_1_mean": float(group1.mean()),
            "group_2_mean": float(group2.mean()),
            "statistic": float(t_stat),
            "p_value": float(p_value),
            "effect_size": float(effect_size) if not np.isnan(effect_size) else np.nan,
            "effect_size_name": "Cohen's d",
            "interpretation": interpretation,
        }

    # ---------------------------------------------------------
    # Test 2: chi-square test for city vs product category mix
    # ---------------------------------------------------------
    purchase_mix = (
        merged.dropna(subset=["city", "category"])[["order_id", "city", "category"]]
        .drop_duplicates()
    )

    contingency_table = pd.crosstab(purchase_mix["city"], purchase_mix["category"])

    if contingency_table.shape[0] >= 2 and contingency_table.shape[1] >= 2:
        chi2_stat, chi2_p, dof, expected = stats.chi2_contingency(contingency_table)
        cramers_v = calculate_cramers_v(chi2_stat, contingency_table)

        if chi2_p < 0.05:
            interpretation = (
                "Reject H0: customer city and purchased product category are associated."
            )
        else:
            interpretation = (
                "Fail to reject H0: no statistically significant association was found "
                "between customer city and purchased product category."
            )

        results["city_category_chi_square"] = {
            "kpi_related": "average_order_value_by_category / revenue_by_city",
            "hypothesis_null": "Customer city and product category are independent.",
            "hypothesis_alternative": "Customer city and product category are associated.",
            "test_used": "Chi-square test of independence",
            "why_this_test": "Used to test whether two categorical variables are associated.",
            "statistic": float(chi2_stat),
            "p_value": float(chi2_p),
            "degrees_of_freedom": int(dof),
            "effect_size": float(cramers_v) if not np.isnan(cramers_v) else np.nan,
            "effect_size_name": "Cramer's V",
            "interpretation": interpretation,
        }

    return results


def create_visualizations(data_dict, kpi_results, stat_results):
    """Create publication-quality charts for all 5 KPIs."""
    os.makedirs("output", exist_ok=True)

    sns.set_theme(style="whitegrid")
    sns.set_palette("colorblind")

    merged = prepare_merged_data(data_dict)

    monthly_revenue = kpi_results["monthly_revenue_trend"].copy()
    revenue_growth = kpi_results["monthly_revenue_growth_rate"].copy()
    weekly_orders = kpi_results["weekly_order_volume"].copy()
    revenue_by_city = kpi_results["revenue_by_city"].copy()
    aov_by_category = kpi_results["average_order_value_by_category"].copy()

    # 1) Monthly revenue trend
    plt.figure(figsize=(10, 5))
    sns.lineplot(data=monthly_revenue, x="order_month", y="monthly_revenue", marker="o")
    plt.title("Monthly revenue trend shows how sales changed over time")
    plt.xlabel("Month")
    plt.ylabel("Revenue")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("output/monthly_revenue_trend.png", dpi=300)
    plt.close()

    # 2) Revenue growth rate
    plt.figure(figsize=(10, 5))
    sns.lineplot(data=revenue_growth, x="order_month", y="growth_rate_pct", marker="o")
    plt.axhline(0, linestyle="--")
    plt.title("Month-over-month revenue growth highlights acceleration and slowdowns")
    plt.xlabel("Month")
    plt.ylabel("Growth Rate (%)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("output/monthly_revenue_growth_rate.png", dpi=300)
    plt.close()

    # 3) Weekly order volume
    plt.figure(figsize=(11, 5))
    sns.lineplot(data=weekly_orders, x="week_start", y="weekly_order_count", marker="o")
    plt.title("Weekly order volume shows fluctuations in customer demand")
    plt.xlabel("Week Start")
    plt.ylabel("Number of Orders")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig("output/weekly_order_volume.png", dpi=300)
    plt.close()

    # 4) Revenue by city
    plt.figure(figsize=(9, 5))
    sns.barplot(data=revenue_by_city, x="city", y="city_revenue")
    plt.title("Revenue concentration by city reveals the strongest markets")
    plt.xlabel("City")
    plt.ylabel("Revenue")
    plt.xticks(rotation=30)
    plt.tight_layout()
    plt.savefig("output/revenue_by_city.png", dpi=300)
    plt.close()

    # 5) Average order value by category
    plt.figure(figsize=(10, 5))
    sns.barplot(data=aov_by_category, x="category", y="avg_order_value")
    plt.title("Average order value differs across product categories")
    plt.xlabel("Category")
    plt.ylabel("Average Order Value")
    plt.xticks(rotation=30)
    plt.tight_layout()
    plt.savefig("output/avg_order_value_by_category.png", dpi=300)
    plt.close()

    # 6) Required multi-panel figure
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))

    sns.lineplot(
        data=monthly_revenue, x="order_month", y="monthly_revenue",
        marker="o", ax=axes[0, 0]
    )
    axes[0, 0].set_title("Monthly revenue trend")
    axes[0, 0].set_xlabel("Month")
    axes[0, 0].set_ylabel("Revenue")
    axes[0, 0].tick_params(axis="x", rotation=45)

    sns.lineplot(
        data=weekly_orders, x="week_start", y="weekly_order_count",
        marker="o", ax=axes[0, 1]
    )
    axes[0, 1].set_title("Weekly order volume")
    axes[0, 1].set_xlabel("Week Start")
    axes[0, 1].set_ylabel("Orders")
    axes[0, 1].tick_params(axis="x", rotation=45)

    sns.barplot(
        data=revenue_by_city, x="city", y="city_revenue",
        ax=axes[1, 0]
    )
    axes[1, 0].set_title("Revenue by city")
    axes[1, 0].set_xlabel("City")
    axes[1, 0].set_ylabel("Revenue")
    axes[1, 0].tick_params(axis="x", rotation=30)

    sns.barplot(
        data=aov_by_category, x="category", y="avg_order_value",
        ax=axes[1, 1]
    )
    axes[1, 1].set_title("Average order value by category")
    axes[1, 1].set_xlabel("Category")
    axes[1, 1].set_ylabel("Avg Order Value")
    axes[1, 1].tick_params(axis="x", rotation=30)

    fig.suptitle("KPI Dashboard Overview for Amman Digital Market", fontsize=14)
    plt.tight_layout()
    plt.savefig("output/kpi_dashboard_overview.png", dpi=300)
    plt.close()

    # 7) Required Seaborn plot: heatmap
    city_category_revenue = (
        merged.dropna(subset=["city", "category"])
        .groupby(["city", "category"])["line_revenue"]
        .sum()
        .unstack(fill_value=0)
    )

    plt.figure(figsize=(10, 6))
    sns.heatmap(city_category_revenue, annot=True, fmt=".0f", cmap="viridis")
    plt.title("Revenue varies across city and product category combinations")
    plt.xlabel("Category")
    plt.ylabel("City")
    plt.tight_layout()
    plt.savefig("output/city_category_heatmap.png", dpi=300)
    plt.close()

    # 8) Extra strong statistical plot: boxplot for top 2 cities
    order_totals = (
        merged.dropna(subset=["city"])
        .groupby(["order_id", "city"], as_index=False)["line_revenue"]
        .sum()
        .rename(columns={"line_revenue": "order_total"})
    )

    top_cities = (
        order_totals.groupby("city")["order_id"]
        .nunique()
        .sort_values(ascending=False)
        .head(2)
        .index.tolist()
    )

    top_city_orders = order_totals[order_totals["city"].isin(top_cities)].copy()

    plt.figure(figsize=(8, 5))
    sns.boxplot(data=top_city_orders, x="city", y="order_total")
    plt.title("Order value distribution differs between the two busiest cities")
    plt.xlabel("City")
    plt.ylabel("Order Total")
    plt.tight_layout()
    plt.savefig("output/order_value_by_top_city_boxplot.png", dpi=300)
    plt.close()


def main():
    """Orchestrate the full analysis pipeline."""
    os.makedirs("output", exist_ok=True)

    engine = connect_db()
    data_dict = extract_data(engine)
    kpi_results = compute_kpis(data_dict)
    stat_results = run_statistical_tests(data_dict)
    create_visualizations(data_dict, kpi_results, stat_results)

    print("KPI results:\n")
    for kpi_name, value in kpi_results.items():
        print(f"=== {kpi_name} ===")
        print(value.head(), "\n")

    print("Statistical test results:\n")
    for test_name, result in stat_results.items():
        print(f"=== {test_name} ===")
        for key, value in result.items():
            print(f"{key}: {value}")
        print()

    print("Charts saved successfully in output/")

if __name__ == "__main__":
    main()
