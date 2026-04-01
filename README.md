[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/Nvxy3054)
# ETL Pipeline — Amman Digital Market

## Overview

This pipeline extracts data from a PostgreSQL database (Amman Digital Market),
transforms it into a customer-level analytics summary, validates data quality,
and loads the result to a new database table and a CSV file.

**Pipeline stages:**
- **Extract** — pulls all four tables (customers, products, orders, order_items) from PostgreSQL
- **Transform** — joins tables, filters bad data, computes revenue metrics, and aggregates to customer level
- **Validate** — runs 5 data quality checks and raises an error if any fail
- **Load** — writes results to the `customer_analytics` PostgreSQL table and `output/customer_analytics.csv`

## Setup

1. Start PostgreSQL container:
```bash
   docker run -d --name postgres-m3-int \
     -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres \
     -e POSTGRES_DB=amman_market \
     -p 5432:5432 -v pgdata_m3_int:/var/lib/postgresql/data \
     postgres:15-alpine
```
2. Load schema and data:
```bash
   docker exec -i postgres-m3-int psql -U postgres -d amman_market < schema.sql
   docker exec -i postgres-m3-int psql -U postgres -d amman_market < seed_data.sql
```
3. Install dependencies: `pip install -r requirements.txt`

## How to Run
```bash
python etl_pipeline.py
```

## Output

`output/customer_analytics.csv` contains one row per customer with these columns:

| Column | Description |
|---|---|
| customer_id | Unique customer identifier |
| customer_name | Full name of the customer |
| city | Customer's city (may be null) |
| total_orders | Count of distinct non-cancelled orders |
| total_revenue | Sum of all line totals (quantity × unit_price) |
| avg_order_value | total_revenue / total_orders |
| top_category | Product category generating the most revenue for this customer |

**ETL stage row counts:**

| Stage | Rows |
|---|---|
| Extracted — customers | 100 |
| Extracted — products | 30 |
| Extracted — orders | 500 |
| Extracted — order_items | 1242 |
| Transformed — customer summary | 100 |
| Loaded — customer_analytics | 100 |

## Quality Checks

| Check | Result | Why |
|---|---|---|
| No nulls in `customer_id` | PASS | Primary key — every row must be identifiable |
| No nulls in `customer_name` | PASS | Required for reporting |
| `total_revenue > 0` | PASS | Zero revenue indicates a join or filter error |
| No duplicate `customer_id` | PASS | Aggregation must produce exactly one row per customer |
| `total_orders > 0` | PASS | Every customer must have at least one valid order |

**Filters applied during transform:**
- Cancelled orders (`status = 'cancelled'`) are excluded before aggregation
- Order items with `quantity > 100` are treated as data entry errors and excluded

---

## License

This repository is provided for educational use only. See [LICENSE](LICENSE) for terms.

You may clone and modify this repository for personal learning and practice, and reference code you wrote here in your professional portfolio. Redistribution outside this course is not permitted.