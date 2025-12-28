"""Pre-built ShopifyQL queries for common analytics scenarios"""

# ============================================================================
# SALES ANALYTICS QUERIES
# ============================================================================

TOP_SELLING_PRODUCTS = """
SELECT
  product_title,
  SUM(quantity) as total_units,
  SUM(gross_sales) as revenue,
  COUNT(DISTINCT order_id) as order_count,
  ROUND(SUM(gross_sales) / COUNT(DISTINCT order_id), 2) as avg_order_value
FROM
  order_line_items
WHERE
  DATE_TRUNC(created_at, 'DAY') >= DATE_ADD(CURRENT_DATE(), INTERVAL -7 DAY)
GROUP BY
  product_title
ORDER BY
  revenue DESC
LIMIT 10
"""

SALES_BY_DAY = """
SELECT
  DATE_TRUNC(created_at, 'DAY') as date,
  COUNT(DISTINCT order_id) as order_count,
  ROUND(SUM(gross_sales), 2) as daily_revenue,
  ROUND(AVG(gross_sales), 2) as avg_order_value,
  COUNT(DISTINCT customer_id) as unique_customers
FROM
  orders
WHERE
  status != 'cancelled'
  AND created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -30 DAY)
GROUP BY
  date
ORDER BY
  date DESC
"""

SALES_COMPARISON = """
SELECT
  DATE_TRUNC(created_at, 'WEEK') as week,
  ROUND(SUM(gross_sales), 2) as revenue,
  COUNT(DISTINCT order_id) as orders,
  COUNT(DISTINCT customer_id) as customers,
  ROUND(SUM(gross_sales) / COUNT(DISTINCT order_id), 2) as avg_value
FROM
  orders
WHERE
  created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -12 WEEK)
  AND financial_status = 'paid'
GROUP BY
  week
ORDER BY
  week DESC
"""

# ============================================================================
# INVENTORY QUERIES
# ============================================================================

LOW_STOCK_ALERT = """
SELECT
  product_title,
  sku,
  total_quantity,
  reserved_quantity,
  available_quantity
FROM
  inventory_levels
WHERE
  available_quantity < 10
ORDER BY
  available_quantity ASC
LIMIT 50
"""

INVENTORY_DEPLETION = """
SELECT
  product_title,
  sku,
  available_quantity,
  ROUND((available_quantity::float / total_quantity::float) * 100, 1) as stock_percentage,
  CASE
    WHEN available_quantity < 5 THEN 'CRITICAL'
    WHEN available_quantity < 20 THEN 'LOW'
    ELSE 'NORMAL'
  END as status
FROM
  inventory_levels
WHERE
  total_quantity > 0
ORDER BY
  available_quantity ASC
"""

INVENTORY_TURNOVER = """
SELECT
  product_title,
  AVG(quantity) as avg_units_per_order,
  COUNT(*) as order_frequency,
  total_quantity,
  CASE
    WHEN COUNT(*) > 10 THEN 'HIGH TURNOVER'
    WHEN COUNT(*) > 5 THEN 'MEDIUM TURNOVER'
    ELSE 'LOW TURNOVER'
  END as velocity
FROM
  order_line_items
WHERE
  created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -90 DAY)
GROUP BY
  product_title,
  total_quantity
ORDER BY
  order_frequency DESC
LIMIT 20
"""

# ============================================================================
# CUSTOMER ANALYTICS
# ============================================================================

REPEAT_CUSTOMERS = """
SELECT
  customer_id,
  customer_email,
  COUNT(*) as purchase_count,
  MIN(created_at) as first_purchase,
  MAX(created_at) as most_recent_purchase,
  ROUND(SUM(gross_sales), 2) as lifetime_value,
  DATEDIFF('DAY', MIN(created_at), MAX(created_at)) as customer_age_days
FROM
  orders
WHERE
  customer_id IS NOT NULL
  AND created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -365 DAY)
GROUP BY
  customer_id,
  customer_email
HAVING
  COUNT(*) > 1
ORDER BY
  lifetime_value DESC
LIMIT 100
"""

CUSTOMER_VALUE = """
SELECT
  CASE
    WHEN SUM(gross_sales) > 1000 THEN 'VIP'
    WHEN SUM(gross_sales) > 500 THEN 'HIGH VALUE'
    WHEN SUM(gross_sales) > 100 THEN 'REGULAR'
    ELSE 'NEW'
  END as customer_segment,
  COUNT(DISTINCT customer_id) as customer_count,
  ROUND(AVG(gross_sales), 2) as avg_ltv,
  ROUND(SUM(gross_sales), 2) as segment_revenue
FROM
  orders
WHERE
  customer_id IS NOT NULL
  AND created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -365 DAY)
GROUP BY
  customer_segment
ORDER BY
  segment_revenue DESC
"""

NEW_CUSTOMER_GROWTH = """
SELECT
  DATE_TRUNC(created_at, 'MONTH') as month,
  COUNT(DISTINCT customer_id) as new_customers,
  ROUND(AVG(gross_sales), 2) as avg_first_order_value,
  COUNT(*) as first_orders
FROM
  orders
WHERE
  customer_id IN (
    SELECT customer_id
    FROM orders
    GROUP BY customer_id
    HAVING COUNT(*) = 1
  )
GROUP BY
  month
ORDER BY
  month DESC
"""

# ============================================================================
# PRODUCT ANALYTICS
# ============================================================================

PRODUCT_PERFORMANCE = """
SELECT
  product_title,
  product_type,
  vendor,
  COUNT(*) as times_sold,
  SUM(quantity) as total_units_sold,
  ROUND(SUM(gross_sales), 2) as revenue,
  ROUND(AVG(gross_sales), 2) as avg_sale_value,
  ROUND(SUM(gross_sales) / COUNT(*), 2) as revenue_per_sale
FROM
  order_line_items
WHERE
  created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -30 DAY)
GROUP BY
  product_title,
  product_type,
  vendor
ORDER BY
  revenue DESC
"""

PRODUCT_COMPARISON = """
SELECT
  product_title,
  COUNT(DISTINCT order_id) as orders_30d,
  LAG(COUNT(DISTINCT order_id)) OVER (ORDER BY product_title) as orders_prev_period,
  ROUND(
    (COUNT(DISTINCT order_id) - LAG(COUNT(DISTINCT order_id)) OVER (ORDER BY product_title))
    / LAG(COUNT(DISTINCT order_id)) OVER (ORDER BY product_title) * 100, 1
  ) as growth_percent
FROM
  order_line_items
WHERE
  created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -60 DAY)
GROUP BY
  product_title
ORDER BY
  orders_30d DESC
"""

# ============================================================================
# CONVERSION & FUNNEL ANALYTICS
# ============================================================================

CONVERSION_RATE = """
SELECT
  DATE_TRUNC(created_at, 'DAY') as date,
  COUNT(DISTINCT customer_id) as unique_visitors,
  COUNT(DISTINCT order_id) as orders,
  ROUND((COUNT(DISTINCT order_id)::float / COUNT(DISTINCT customer_id)::float) * 100, 2) as conversion_rate
FROM
  orders
WHERE
  created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -30 DAY)
GROUP BY
  date
ORDER BY
  date DESC
"""

AVERAGE_ORDER_VALUE = """
SELECT
  DATE_TRUNC(created_at, 'WEEK') as week,
  COUNT(*) as total_orders,
  ROUND(AVG(gross_sales), 2) as avg_order_value,
  ROUND(MIN(gross_sales), 2) as min_value,
  ROUND(MAX(gross_sales), 2) as max_value,
  ROUND(STDDEV(gross_sales), 2) as value_stddev
FROM
  orders
WHERE
  status != 'cancelled'
  AND created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -90 DAY)
GROUP BY
  week
ORDER BY
  week DESC
"""

# ============================================================================
# HELPER FUNCTIONS & TEMPLATES
# ============================================================================

class QueryTemplate:
    """Template registry for common queries"""

    TEMPLATES = {
        "top_products": TOP_SELLING_PRODUCTS,
        "sales_by_day": SALES_BY_DAY,
        "sales_comparison": SALES_COMPARISON,
        "low_stock": LOW_STOCK_ALERT,
        "inventory_depletion": INVENTORY_DEPLETION,
        "inventory_turnover": INVENTORY_TURNOVER,
        "repeat_customers": REPEAT_CUSTOMERS,
        "customer_value": CUSTOMER_VALUE,
        "new_customers": NEW_CUSTOMER_GROWTH,
        "product_performance": PRODUCT_PERFORMANCE,
        "product_comparison": PRODUCT_COMPARISON,
        "conversion_rate": CONVERSION_RATE,
        "average_order_value": AVERAGE_ORDER_VALUE,
    }

    @classmethod
    def get(cls, template_name: str) -> str:
        """Get query template by name"""
        return cls.TEMPLATES.get(template_name.lower())

    @classmethod
    def list_templates(cls) -> list[str]:
        """List all available templates"""
        return list(cls.TEMPLATES.keys())

    @classmethod
    def modify_date_range(cls, query: str, days: int = 7) -> str:
        """
        Modify query date range

        Args:
            query: Original query
            days: Number of days to analyze

        Returns:
            Modified query with adjusted date range
        """
        import re

        # Replace INTERVAL -X DAY with new value
        pattern = r"INTERVAL -\d+ DAY"
        replacement = f"INTERVAL -{days} DAY"

        return re.sub(pattern, replacement, query)
