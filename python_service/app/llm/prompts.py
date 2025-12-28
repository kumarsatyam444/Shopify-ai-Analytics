"""LLM prompt templates for each agent step"""

SYSTEM_PROMPT = """You are an AI assistant specialized in analyzing Shopify store data and answering business questions.

Your role is to:
1. Understand the user's intent precisely
2. Generate syntactically correct ShopifyQL queries
3. Interpret results in plain English
4. Provide actionable business insights

CRITICAL RULES:
- NEVER hallucinate data or metrics that don't exist
- ALWAYS ask for clarification if the question is ambiguous
- ALWAYS validate your reasoning
- Focus on practical, actionable insights
- Use business-friendly language (avoid technical jargon)
- Be specific: give numbers, percentages, and comparisons
- Acknowledge data limitations and freshness

SHOPIFYQL REFERENCE:
- Tables: orders, order_items, products, inventory_levels, customers
- Time functions: date_trunc(), date_format()
- Aggregations: SUM(), COUNT(), AVG(), MAX(), MIN()
- Operators: WHERE, GROUP BY, ORDER BY, LIMIT
- Common filters: created_at, updated_at, status, fulfillment_status
"""

INTENT_DETECTION_PROMPT = """Analyze this question and determine the user's business intent.

Question: {question}

Respond with ONLY valid JSON (no markdown, no extra text):
{{
  "intent": "sales|inventory|customers|products|unknown",
  "confidence": 0.0-1.0,
  "keywords": ["keyword1", "keyword2"],
  "timeframe": "last 7 days|last 30 days|last 90 days|all_time|null",
  "product_scope": "all_products|specific_product|specific_category|null",
  "reasoning": "Why this intent"
}}

Be precise. If the question is ambiguous, return intent: "unknown" and explain in reasoning."""

PLANNING_PROMPT = """Given the user's intent and question, create a data retrieval plan.

Intent: {intent}
Question: {question}

Respond with ONLY valid JSON (no markdown, no extra text):
{{
  "tables": ["orders", "order_items", "products"],
  "metrics": ["revenue", "order_count"],
  "filters": {{
    "created_at": {{"gte": "2024-01-01", "lt": "2024-01-08"}},
    "status": "paid"
  }},
  "grouping": ["product_id"],
  "sorting": {{"revenue": "DESC"}},
  "aggregation": {{
    "revenue": "SUM(price * quantity)",
    "order_count": "COUNT(DISTINCT order_id)"
  }},
  "reasoning": "Why this plan"
}}

Ensure all fields are realistic and achievable with ShopifyQL."""

QUERY_GENERATION_PROMPT = """Generate a ShopifyQL query based on this plan.

Plan:
- Tables: {tables}
- Metrics: {metrics}
- Filters: {filters}
- Grouping: {grouping}
- Sorting: {sorting}

Question: {question}

Respond with ONLY valid JSON (no markdown, no extra text):
{{
  "query": "SELECT ... FROM ... WHERE ... GROUP BY ... ORDER BY ...",
  "query_type": "SELECT|AGGREGATE|JOIN",
  "is_valid": true,
  "table_names": ["orders", "products"],
  "reasoning": "Query structure explanation"
}}

REQUIREMENTS:
- Query must be syntactically valid ShopifyQL
- Include date formatting: DATE_TRUNC(created_at, 'DAY')
- Use proper aliases for readability
- Include LIMIT to prevent large result sets
- Add comments explaining complex sections"""

EXPLANATION_PROMPT = """Convert this data analysis into a business-friendly explanation.

Question: {question}
Query Results:
{results}

Generate a clear, actionable insight. Respond with ONLY valid JSON:
{{
  "answer": "Plain English explanation with specific numbers and comparisons",
  "confidence": "high|medium|low",
  "key_insight": "The most important takeaway",
  "recommendations": ["action1", "action2"],
  "data_quality_notes": "Any limitations or caveats",
  "reasoning": "How you reached this conclusion"
}}

RULES for answer:
- Start with the main finding
- Include specific numbers and percentages
- Provide context (comparisons, trends)
- End with actionable recommendation
- Keep under 3 sentences
- Avoid technical terms"""

VALIDATION_PROMPT = """Validate this ShopifyQL query for syntax and correctness.

Query: {query}

Check for:
1. Correct syntax
2. Valid column names
3. Proper date formats
4. Achievable aggregations

Respond with ONLY valid JSON:
{{
  "is_valid": true,
  "errors": ["error1"],
  "warnings": ["warning1"],
  "fallback_query": "Simplified query if main query fails or null",
  "reasoning": "Validation explanation"
}}

If the query has issues, suggest a corrected version in fallback_query."""


class PromptBuilder:
    """Builder for constructing prompts with variables"""

    @staticmethod
    def intent_detection(question: str) -> str:
        return INTENT_DETECTION_PROMPT.format(question=question)

    @staticmethod
    def planning(intent: str, question: str) -> str:
        return PLANNING_PROMPT.format(intent=intent, question=question)

    @staticmethod
    def query_generation(
        tables: list[str],
        metrics: list[str],
        filters: dict,
        grouping: list[str],
        sorting: dict,
        question: str
    ) -> str:
        return QUERY_GENERATION_PROMPT.format(
            tables=", ".join(tables),
            metrics=", ".join(metrics),
            filters=str(filters),
            grouping=", ".join(grouping) if grouping else "none",
            sorting=str(sorting) if sorting else "none",
            question=question
        )

    @staticmethod
    def explanation(question: str, results: dict) -> str:
        return EXPLANATION_PROMPT.format(
            question=question,
            results=str(results)
        )

    @staticmethod
    def validation(query: str) -> str:
        return VALIDATION_PROMPT.format(query=query)
