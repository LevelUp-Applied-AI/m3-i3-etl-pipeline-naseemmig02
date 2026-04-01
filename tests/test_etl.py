"""Tests for the ETL pipeline.

Write at least 3 tests:
1. test_transform_filters_cancelled — cancelled orders excluded after transform
2. test_transform_filters_suspicious_quantity — quantities > 100 excluded
3. test_validate_catches_nulls — validate() raises ValueError on null customer_id
"""
import pandas as pd
import pytest
from etl_pipeline import transform, validate


# ── Shared helper ─────────────────────────────────────────────────────────────

def make_test_data(order_status="completed", quantity=5):
    """Build the four minimal DataFrames needed by transform()."""
    customers = pd.DataFrame({
        "customer_id":   [1],
        "customer_name": ["Naseem Test"],
        "city":          ["Amman"],
    })
    products = pd.DataFrame({
        "product_id": [1],
        "category":   ["Electronics"],
        "unit_price": [100.0],
    })
    orders = pd.DataFrame({
        "order_id":    [1],
        "customer_id": [1],
        "status":      [order_status],
    })
    order_items = pd.DataFrame({
        "item_id":    [1],
        "order_id":   [1],
        "product_id": [1],
        "quantity":   [quantity],
    })
    return {
        "customers":   customers,
        "products":    products,
        "orders":      orders,
        "order_items": order_items,
    }


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_transform_filters_cancelled():
    """Create test DataFrames with a cancelled order. Confirm it's excluded."""
    data = make_test_data(order_status="cancelled")
    result = transform(data)
    assert len(result) == 0, "Expected no rows — cancelled order should be filtered out"


def test_transform_filters_suspicious_quantity():
    """Create test DataFrames with quantity > 100. Confirm it's excluded."""
    data = make_test_data(quantity=101)
    result = transform(data)
    assert len(result) == 0, "Expected no rows — suspicious quantity should be filtered out"


def test_validate_catches_nulls():
    """Create a DataFrame with null customer_id. Confirm validate() raises ValueError."""
    bad_df = pd.DataFrame({
        "customer_id":     [None],
        "customer_name":   ["Someone"],
        "total_orders":    [1],
        "total_revenue":   [50.0],
        "avg_order_value": [50.0],
        "top_category":    ["Electronics"],
    })
    with pytest.raises(ValueError):
        validate(bad_df)