"""ETL Pipeline — Amman Digital Market Customer Analytics

Extracts data from PostgreSQL, transforms it into customer-level summaries,
validates data quality, and loads results to a database table and CSV file.
"""
from sqlalchemy import create_engine
import pandas as pd
import os
from pathlib import Path


def extract(engine):
    """Extract all source tables from PostgreSQL into DataFrames.

    Args:
        engine: SQLAlchemy engine connected to the amman_market database

    Returns:
        dict: {"customers": df, "products": df, "orders": df, "order_items": df}
    """
    print("Extracting data from PostgreSQL...")

    data = {
        "customers":   pd.read_sql("SELECT * FROM customers", engine),
        "products":    pd.read_sql("SELECT * FROM products", engine),
        "orders":      pd.read_sql("SELECT * FROM orders", engine),
        "order_items": pd.read_sql("SELECT * FROM order_items", engine),
    }

    for name, df in data.items():
        print(f"  {name}: {len(df)} rows")

    return data


def transform(data_dict):
    """Transform raw data into customer-level analytics summary.

    Steps:
    1. Join orders with order_items and products
    2. Compute line_total (quantity * unit_price)
    3. Filter out cancelled orders (status = 'cancelled')
    4. Filter out suspicious quantities (quantity > 100)
    5. Aggregate to customer level: total_orders, total_revenue,
       avg_order_value, top_category

    Args:
        data_dict: dict of DataFrames from extract()

    Returns:
        DataFrame: customer-level summary with columns:
            customer_id, customer_name, city, total_orders,
            total_revenue, avg_order_value, top_category
    """
    print("\nTransforming data...")

    customers   = data_dict["customers"]
    products    = data_dict["products"]
    orders      = data_dict["orders"]
    order_items = data_dict["order_items"]

    # Step 3: Filter out cancelled orders
    orders_active = orders[orders["status"] != "cancelled"]

    # Step 1: Join order_items → orders → products
    df = order_items.merge(orders_active, on="order_id")
    df = df.merge(products[["product_id", "category", "unit_price"]], on="product_id")

    # Step 4: Filter suspicious quantities
    df = df[df["quantity"] <= 100]

    # Step 2: Compute line total
    df["line_total"] = df["quantity"] * df["unit_price"]

    # Step 5a: Top category per customer (category with highest total revenue)
    top_cat = (
        df.groupby(["customer_id", "category"])["line_total"]
        .sum()
        .reset_index()
        .sort_values("line_total", ascending=False)
        .drop_duplicates(subset="customer_id")
        .rename(columns={"category": "top_category"})
        [["customer_id", "top_category"]]
    )

    # Step 5b: Customer-level aggregation
    summary = (
        df.groupby("customer_id")
        .agg(
            total_orders=("order_id", "nunique"),
            total_revenue=("line_total", "sum"),
        )
        .reset_index()
    )

    summary["avg_order_value"] = summary["total_revenue"] / summary["total_orders"]

    # Attach customer name, city, and top category
    summary = summary.merge(
        customers[["customer_id", "customer_name", "city"]],
        on="customer_id"

    )
    summary = summary.merge(top_cat, on="customer_id")

    # Reorder columns to match docstring
    summary = summary[[
        "customer_id", "customer_name", "city",
        "total_orders", "total_revenue",
        "avg_order_value", "top_category"
    ]]

    print(f"  Transformed summary: {len(summary)} customers")
    return summary


def validate(df):
    """Run data quality checks on the transformed DataFrame.

    Checks:
    - No nulls in customer_id or customer_name
    - total_revenue > 0 for all customers
    - No duplicate customer_ids
    - total_orders > 0 for all customers

    Args:
        df: transformed customer summary DataFrame

    Returns:
        dict: {check_name: bool} for each check

    Raises:
        ValueError: if any critical check fails
    """
    print("\nValidating data...")

    results = {}

    def check(name, condition):
        passed = bool(condition)
        results[name] = passed
        print(f"  {'PASS' if passed else 'FAIL'} — {name}")

    check("no_null_customer_id",      df["customer_id"].notna().all())
    check("no_null_customer_name",    df["customer_name"].notna().all())
    check("total_revenue_positive",   (df["total_revenue"] > 0).all())
    check("no_duplicate_customer_id", not df["customer_id"].duplicated().any())
    check("total_orders_positive",    (df["total_orders"] > 0).all())

    if not all(results.values()):
        failed = [k for k, v in results.items() if not v]
        raise ValueError(f"Critical validation checks failed: {failed}")

    return results


def load(df, engine, csv_path):
    """Load customer summary to PostgreSQL table and CSV file.

    Args:
        df: validated customer summary DataFrame
        engine: SQLAlchemy engine
        csv_path: path for CSV output
    """
    print("\nLoading data...")

    # Ensure output directory exists
    Path(csv_path).parent.mkdir(parents=True, exist_ok=True)

    # Write to PostgreSQL
    df.to_sql("customer_analytics", engine, if_exists="replace", index=False)

    # Write to CSV
    df.to_csv(csv_path, index=False)

    print(f"  Loaded {len(df)} rows to customer_analytics table")
    print(f"  Saved to {csv_path}")


def main():
    """Orchestrate the ETL pipeline: extract -> transform -> validate -> load."""
    # 1. Create engine from DATABASE_URL env var or fall back to default
    db_url = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://postgres:postgres@localhost:5432/amman_market"
    )
    engine = create_engine(db_url)

    # 2. Extract
    data = extract(engine)

    # 3. Transform
    summary = transform(data)

    # 4. Validate
    validate(summary)

    # 5. Load to customer_analytics table and output/customer_analytics.csv
    load(summary, engine, "output/customer_analytics.csv")

    print("\nETL pipeline complete.")


if __name__ == "__main__":
    main()