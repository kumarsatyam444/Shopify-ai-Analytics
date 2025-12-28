# Architecture Diagrams & Visual References

## 1. System Architecture (High Level)

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         CLIENT APPLICATION                             │
│                    (Web / Mobile / CLI)                                 │
└────────────────────────────────┬────────────────────────────────────────┘
                                 │
                                 │ HTTP/REST
                                 ▼
        ┌────────────────────────────────────────────┐
        │     RAILS API GATEWAY (Port 3000)          │
        │                                             │
        │  ┌─ OAuth Controller                       │
        │  │  ├─ GET /oauth/authorize               │
        │  │  └─ GET /oauth/callback                │
        │  │                                         │
        │  ├─ Questions Controller                   │
        │  │  └─ POST /api/v1/questions             │
        │  │                                         │
        │  └─ Services                               │
        │     ├─ ShopifyOAuthService                │
        │     ├─ PythonAgentService                 │
        │     └─ TokenManager                       │
        │                                             │
        │  ┌─ Models                                 │
        │  │  ├─ Shop                               │
        │  │  ├─ ShopifyToken (Encrypted)           │
        │  │  └─ QueryCache                         │
        └────────────────────────────────────────────┘
                     │
                     │ HTTP + Bearer Token
                     ▼
        ┌────────────────────────────────────────────┐
        │   PYTHON AI SERVICE (Port 8000)            │
        │                                             │
        │  ┌─ FastAPI Application                   │
        │  │  ├─ POST /analyze                      │
        │  │  └─ GET /health                        │
        │  │                                         │
        │  ├─ 5-Step Agent Pipeline                │
        │  │  ├─ 1. Intent Detection               │
        │  │  ├─ 2. Planning                       │
        │  │  ├─ 3. Query Generation               │
        │  │  ├─ 4. Validation & Execution         │
        │  │  └─ 5. Explanation                    │
        │  │                                         │
        │  ├─ LLM Integration                       │
        │  │  ├─ OpenAI GPT-4                      │
        │  │  ├─ Prompt Templates                   │
        │  │  └─ Response Validation                │
        │  │                                         │
        │  └─ Shopify Client                        │
        │     ├─ GraphQL Executor                   │
        │     ├─ Query Templates (13)               │
        │     └─ Error Handling                     │
        └────────────────────────────────────────────┘
                     │
                     │ GraphQL
                     ▼
        ┌────────────────────────────────────────────┐
        │    SHOPIFY ADMIN API                       │
        │   (https://api.shopify.com/graphql)        │
        │                                             │
        │  Tables/Objects:                           │
        │  ├─ orders                                │
        │  ├─ order_items                           │
        │  ├─ products                              │
        │  ├─ customers                             │
        │  └─ inventory_levels                      │
        └────────────────────────────────────────────┘

SUPPORTING SERVICES:
┌─────────────────────────┐  ┌──────────────────┐  ┌────────────────┐
│  PostgreSQL (5432)      │  │  Redis (6379)    │  │  OpenAI API    │
│                         │  │                  │  │                │
│  ├─ shops               │  │  ├─ Cache        │  │  GPT-4         │
│  ├─ shopify_tokens      │  │  ├─ Queue        │  │  Embedding     │
│  └─ query_caches        │  │  └─ Sessions     │  │                │
└─────────────────────────┘  └──────────────────┘  └────────────────┘
```

---

## 2. 5-Step Agent Pipeline (Detailed)

```
INPUT: Natural Language Question
│
└─ "What are my top 5 products this week?"
   │
   ▼
┌────────────────────────────────────────────────────────────┐
│ STEP 1: INTENT DETECTION                                  │
│ ────────────────────────────────────────────────────────── │
│                                                             │
│ LLM Prompt: Classify business intent                      │
│                                                             │
│ Output Schema:                                             │
│ {                                                          │
│   "intent": "sales",          # SALES|INVENTORY|...       │
│   "confidence": 0.95,          # 0.0 - 1.0               │
│   "keywords": ["revenue", "products"],                    │
│   "timeframe": "last_7_days",                             │
│   "product_scope": null,                                  │
│   "reasoning": "User asking about product revenue"        │
│ }                                                          │
│                                                             │
│ ✓ Intent: SALES, Confidence: 0.95                        │
└────────────────────────────────────────────────────────────┘
   │
   ▼
┌────────────────────────────────────────────────────────────┐
│ STEP 2: PLANNING                                           │
│ ────────────────────────────────────────────────────────── │
│                                                             │
│ Decision: What data do we need?                           │
│                                                             │
│ Output Schema:                                             │
│ {                                                          │
│   "tables": ["orders", "order_items", "products"],        │
│   "metrics": ["revenue", "order_count"],                  │
│   "filters": {                                            │
│     "created_at": {"gte": "LAST_7_DAYS"},                │
│     "status": "paid"                                      │
│   },                                                       │
│   "grouping": ["product_id", "product_title"],            │
│   "sorting": {"revenue": "DESC"},                         │
│   "aggregation": {                                        │
│     "revenue": "SUM(price * quantity)",                  │
│     "orders": "COUNT(DISTINCT order_id)"                │
│   }                                                        │
│ }                                                          │
│                                                             │
│ ✓ Plan created: 3 tables, 2 metrics                       │
└────────────────────────────────────────────────────────────┘
   │
   ▼
┌────────────────────────────────────────────────────────────┐
│ STEP 3: QUERY GENERATION                                  │
│ ────────────────────────────────────────────────────────── │
│                                                             │
│ Generate ShopifyQL from plan                             │
│                                                             │
│ Output:                                                    │
│ """                                                        │
│ SELECT                                                     │
│   product_title,                                          │
│   SUM(price * quantity) as revenue,                      │
│   COUNT(DISTINCT order_id) as orders                     │
│ FROM order_items                                          │
│ WHERE created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL   │
│   -7 DAY) AND status = 'paid'                            │
│ GROUP BY product_title                                    │
│ ORDER BY revenue DESC                                     │
│ LIMIT 5                                                   │
│ """                                                        │
│                                                             │
│ Validation:                                                │
│  ✓ SELECT present                                         │
│  ✓ FROM present                                           │
│  ✓ Balanced parentheses                                   │
│  ✓ No dangerous patterns                                  │
│  ✓ Proper ORDER BY                                        │
└────────────────────────────────────────────────────────────┘
   │
   ▼
┌────────────────────────────────────────────────────────────┐
│ STEP 4: VALIDATION & EXECUTION                            │
│ ────────────────────────────────────────────────────────── │
│                                                             │
│ 4A. LLM Validates Syntax                                  │
│     ✓ Query is valid                                      │
│                                                             │
│ 4B. Execute Against Shopify                               │
│     GraphQL Request:                                       │
│     POST https://api.shopify.com/admin/graphql            │
│     Header: X-Shopify-Access-Token: shpat_...             │
│     Body: { query: "..." }                                │
│                                                             │
│ 4C. Handle Results                                        │
│     [                                                      │
│       {                                                    │
│         "product_title": "Widget A",                      │
│         "revenue": 5200.00,                               │
│         "orders": 42                                      │
│       },                                                   │
│       { "product_title": "Widget B", ... },               │
│       ...                                                  │
│     ]                                                      │
│                                                             │
│ 4D. Error Handling                                        │
│     IF error:                                              │
│       - Try fallback query (simplified)                   │
│       - Or return "No data found" message                 │
│                                                             │
│ ✓ Returned 5 products                                     │
└────────────────────────────────────────────────────────────┘
   │
   ▼
┌────────────────────────────────────────────────────────────┐
│ STEP 5: EXPLANATION & INSIGHTS                            │
│ ────────────────────────────────────────────────────────── │
│                                                             │
│ Convert data → business language                         │
│                                                             │
│ Output:                                                    │
│ {                                                          │
│   "answer": "Widget A is your top product with $5,200    │
│              revenue from 42 orders this week, up 15%    │
│              from last week. Consider increasing stock.", │
│   "confidence": "high",                                   │
│   "data": [                                               │
│     {"product": "Widget A", "revenue": 5200, "orders": 42}│
│     ...                                                    │
│   ],                                                       │
│   "metadata": {                                           │
│     "intent": "sales",                                    │
│     "intent_confidence": 0.95,                            │
│     "query": "SELECT...",                                │
│     "execution_time_ms": 1250,                            │
│     "data_points_analyzed": 42,                           │
│     "key_insight": "Widget A leads by 36% margin",        │
│     "recommendations": ["Increase stock", "Feature in    │
│                         promotions"]                      │
│   }                                                        │
│ }                                                          │
│                                                             │
│ ✓ Human-friendly explanation generated                    │
└────────────────────────────────────────────────────────────┘
   │
   ▼
OUTPUT: AnalysisResponse (sent to Rails → Client)
```

---

## 3. OAuth Flow (Store Connection)

```
┌──────────┐                ┌──────────────┐              ┌────────────┐
│  Client  │                │  Rails API   │              │  Shopify   │
└────┬─────┘                └──────┬───────┘              └──────┬─────┘
     │                             │                             │
     │ 1. Click "Connect Store"    │                             │
     ├────────────────────────────►│                             │
     │                             │ 2. Redirect to OAuth        │
     │                             ├────────────────────────────►│
     │                             │    client_id, scopes, state │
     │                             │                             │
     │                             │  [User authorizes on UI]    │
     │                             │                             │
     │ 3. Authorization callback   │                             │
     │ (includes code & state)     │                             │
     │◄────────────────────────────┼─────────────────────────────┤
     │                             │                             │
     │                             │ 4. Exchange code for token  │
     │                             ├────────────────────────────►│
     │                             │    code, client_id, secret  │
     │                             │                             │
     │                             │ 5. Return access token      │
     │                             │◄────────────────────────────┤
     │                             │    access_token, scope      │
     │                             │                             │
     │                             │ 6. Store token (encrypted)  │
     │                             │    DB: ShopifyToken         │
     │                             │                             │
     │ 7. Success response         │                             │
     │◄────────────────────────────┤                             │
     │    { success: true }        │                             │
     │                             │                             │
```

---

## 4. Question Analysis Request Flow

```
CLIENT REQUEST:
POST /api/v1/questions
{
  "store_id": "mystore.myshopify.com",
  "question": "Top 5 products by revenue?"
}
│
▼
┌──────────────────────────────────────────┐
│ RAILS API (QuestionsController)         │
├──────────────────────────────────────────┤
│                                          │
│ 1. Validate inputs                       │
│    ✓ store_id present                    │
│    ✓ question length 3-500 chars         │
│                                          │
│ 2. Authenticate shop                     │
│    ✓ Shop exists in DB                   │
│    ✓ Shop is active                      │
│    ✓ OAuth complete                      │
│                                          │
│ 3. Retrieve access token                 │
│    ✓ Decrypt token from DB               │
│    ✓ Check expiration                    │
│                                          │
│ 4. Record usage                          │
│    - Update last_used_at                 │
│    - Increment usage_count               │
│                                          │
│ 5. Call Python service                   │
│    POST http://python_service:8000/...  │
│    Headers: Authorization: Bearer ...    │
│    Body: { store_id, question, token }  │
│                                          │
└──────────────────────────────────────────┘
            │
            ▼ (Agent pipeline runs here - see above)
            │
┌──────────────────────────────────────────┐
│ PYTHON AI SERVICE (Agent)                │
├──────────────────────────────────────────┤
│ (5-step pipeline as shown above)         │
└──────────────────────────────────────────┘
            │
            ▼
┌──────────────────────────────────────────┐
│ RAILS API (Format response)              │
├──────────────────────────────────────────┤
│                                          │
│ 1. Cache result (optional)               │
│    QueryCache.cache_result(...)          │
│                                          │
│ 2. Format response                       │
│    { success: true, data: {...} }       │
│                                          │
│ 3. Add execution metadata                │
│    - execution_time_ms                   │
│    - timestamp                           │
│                                          │
│ 4. Return to client (JSON)               │
│                                          │
└──────────────────────────────────────────┘
            │
            ▼
CLIENT RESPONSE:
{
  "success": true,
  "data": {
    "answer": "Widget A leads with $5,200...",
    "confidence": "high",
    "metadata": {
      "intent": "sales",
      "execution_time_ms": 1250,
      "data_points_analyzed": 42,
      "reasoning": "Based on..."
    }
  }
}
```

---

## 5. Error Handling Flow

```
Question Input
│
├─ STEP 1: Intent Detection
│  │
│  ├─ ✓ Detected (confidence > 0.6)
│  │  │
│  │  └─ Continue to Step 2
│  │
│  └─ ✗ Ambiguous (confidence < 0.6)
│     │
│     └─ Return: "Please clarify..."
│
├─ STEP 2: Planning
│  │
│  ├─ ✓ Plan created
│  │  │
│  │  └─ Continue to Step 3
│  │
│  └─ ✗ Planning failed
│     │
│     └─ Return: "Unable to analyze..."
│
├─ STEP 3: Query Generation
│  │
│  ├─ ✓ Query generated
│  │  │
│  │  └─ Continue to Step 4
│  │
│  └─ ✗ Generation failed
│     │
│     └─ Return: "Query creation failed..."
│
├─ STEP 4: Validation & Execution
│  │
│  ├─ ✓ Query executed successfully
│  │  │
│  │  ├─ ✓ Data found
│  │  │  │
│  │  │  └─ Continue to Step 5
│  │  │
│  │  └─ ✗ No data found
│  │     │
│  │     └─ Try fallback query
│  │        │
│  │        ├─ ✓ Fallback succeeds
│  │        │  │
│  │        │  └─ Continue to Step 5
│  │        │
│  │        └─ ✗ Fallback fails
│  │           │
│  │           └─ Return: "No results found"
│  │
│  └─ ✗ Query execution failed
│     │
│     ├─ Timeout error?
│     │  └─ Try fallback with LIMIT clause
│     │
│     ├─ Rate limit?
│     │  └─ Queue and retry with backoff
│     │
│     └─ Token expired?
│        └─ Return: "Please reconnect"
│
└─ STEP 5: Explanation
   │
   ├─ ✓ Explanation generated
   │  │
   │  └─ Return complete response
   │
   └─ ✗ LLM unavailable
      │
      └─ Return raw data with warning
```

---

## 6. Database Schema (ERD)

```
┌─────────────────────┐
│      SHOPS          │
├─────────────────────┤
│ id: bigint (PK)     │
│ shop_domain: string │
│ api_key: string     │
│ api_secret: string  │
│ active: boolean     │
│ oauth_complete_at   │
│ metadata: jsonb     │
│ created_at          │
│ updated_at          │
└──────────┬──────────┘
           │ 1
           │ has_one
           │
           ▼ N
┌──────────────────────────┐
│   SHOPIFY_TOKENS        │
├──────────────────────────┤
│ id: bigint (PK)          │
│ shop_id: bigint (FK)     │
│ encrypted_token: text    │
│ encrypted_token_iv       │
│ scopes: string           │
│ expires_at: datetime     │
│ usage_count: integer     │
│ last_used_at: datetime   │
│ created_at               │
│ updated_at               │
└──────────────────────────┘

┌──────────────────────────┐
│   QUERY_CACHES          │
├──────────────────────────┤
│ id: bigint (PK)          │
│ shop_id: bigint (FK)     │
│ query_hash: string (IDX) │
│ result: jsonb            │
│ expires_at: datetime     │
│ created_at               │
│ updated_at               │
└──────────────────────────┘
```

---

## 7. Component Interaction Matrix

```
                    ┌─────────┬────────┬────────┬────────┬───────┐
                    │ OAuth   │Orch.   │ Intent │Planner │ Query │
                    │Service  │Python  │Detect  │        │ Gen   │
├─────────────────────────────────────────────────────────────────┤
│ Questions Ctrl    │    ✓    │   ✓    │        │        │       │
├─────────────────────────────────────────────────────────────────┤
│ Python Service    │         │   ✓    │   ✓    │   ✓    │   ✓   │
├─────────────────────────────────────────────────────────────────┤
│ LLM Client        │         │   ✓    │   ✓    │   ✓    │   ✓   │
├─────────────────────────────────────────────────────────────────┤
│ Shopify Client    │    ✓    │        │        │        │   ✓   │
├─────────────────────────────────────────────────────────────────┤
│ Database          │    ✓    │        │        │        │       │
└─────────────────────────────────────────────────────────────────┘

                    ┌─────────┬────────┬──────────┬───────────┐
                    │Validator│Explainer│Cache    │  Token    │
                    │         │         │Manager  │  Manager  │
├──────────────────────────────────────────────────────────────┤
│ Shopify Client    │    ✓    │         │         │           │
├──────────────────────────────────────────────────────────────┤
│ Python Service    │    ✓    │    ✓    │    ✓    │           │
├──────────────────────────────────────────────────────────────┤
│ Questions Ctrl    │         │         │    ✓    │     ✓     │
├──────────────────────────────────────────────────────────────┤
│ OAuth Controller  │         │         │         │     ✓     │
└──────────────────────────────────────────────────────────────┘
```

---

## 8. Deployment Architecture (Docker)

```
┌──────────────────────────────────────────────────────────────────┐
│                         DOCKER COMPOSE                           │
│                                                                   │
│  ┌──────────────────┐  ┌──────────────┐  ┌────────────────┐    │
│  │   PostgreSQL     │  │    Redis     │  │  Python Svc    │    │
│  │   (Port 5432)    │  │  (Port 6379) │  │  (Port 8000)   │    │
│  │                  │  │              │  │                │    │
│  │  - shops         │  │  - Cache     │  │  FastAPI       │    │
│  │  - tokens        │  │  - Queues    │  │  - Agent       │    │
│  │  - caches        │  │  - Sessions  │  │  - LLM Calls   │    │
│  │                  │  │              │  │  - Shopify API │    │
│  └──────────────────┘  └──────────────┘  └────────────────┘    │
│           ▲                     ▲                 ▲              │
│           │                     │                 │              │
│           └─────────────────────┼─────────────────┘              │
│                                 │                                │
│                    ┌────────────▼─────────────┐                 │
│                    │   Rails API (3000)       │                 │
│                    │                          │                 │
│                    │  Controllers             │                 │
│                    │  - Questions             │                 │
│                    │  - OAuth                 │                 │
│                    │                          │                 │
│                    │  Services                │                 │
│                    │  - OAuth Handler         │                 │
│                    │  - Python Client         │                 │
│                    │                          │                 │
│                    │  Models                  │                 │
│                    │  - Shop                  │                 │
│                    │  - Token                 │                 │
│                    │  - Cache                 │                 │
│                    └────────────┬─────────────┘                 │
│                                 │                                │
│                                 ▼                                │
│                            HTTP / REST                           │
│                                 │                                │
└──────────────────────────────────┼──────────────────────────────┘
                                   │
                                   ▼
                            ┌────────────────┐
                            │  Shopify API   │
                            │   (GraphQL)    │
                            └────────────────┘
                                   │
                                   ▼
                            ┌────────────────┐
                            │  OpenAI API    │
                            │   (GPT-4)      │
                            └────────────────┘
```

---

## 9. Request Timeline (Example)

```
Time    Source          Action                          Duration
────────────────────────────────────────────────────────────────
 0ms    Client          POST /api/v1/questions         
        ↓
50ms    Rails           Validate inputs
        ↓
60ms    Rails           Retrieve token from DB (50ms)
        ↓
70ms    Rails           Call Python service
        ↓
80ms    Python          STEP 1: Intent detection (150ms)
        ↓                  - Call LLM
        ↓                  - Parse response
        ↓                  - Validate intent
        ↓
230ms   Python          STEP 2: Planning (100ms)
        ↓                  - Call LLM with intent
        ↓                  - Create plan
        ↓
330ms   Python          STEP 3: Query generation (120ms)
        ↓                  - Call LLM
        ↓                  - Validate syntax
        ↓
450ms   Python          STEP 4: Validation & execution (250ms)
        ↓                  - LLM validates
        ↓                  - Shopify API call (200ms)
        ↓                  - Process results
        ↓
700ms   Python          STEP 5: Explanation (100ms)
        ↓                  - Call LLM
        ↓                  - Format response
        ↓
800ms   Rails           Format response
        ↓
810ms   Rails           Cache result (10ms)
        ↓
820ms   Client          Response received
        ↓
────────────────────────────────────────────────────────────────
TOTAL:  ~820ms (0.82 seconds)

Breakdown:
- Rails overhead: ~40ms (5%)
- LLM calls: ~470ms (57%)
- Shopify API: ~200ms (24%)
- Python processing: ~110ms (14%)
```

---

## 10. Error Handling Decision Tree

```
                          Question
                             │
                             ▼
                    ┌─────────────────┐
                    │ Is question     │
                    │ valid format?   │
                    └────┬────────┬───┘
                    YES  │        │  NO
                         │        └──────► 400 Bad Request
                         │
                         ▼
                    ┌─────────────────┐
                    │ Does store      │
                    │ exist & active? │
                    └────┬────────┬───┘
                    YES  │        │  NO
                         │        └──────► 404 Not Found
                         │
                         ▼
                    ┌─────────────────┐
                    │ Is token valid? │
                    └────┬────────┬───┘
                    YES  │        │  NO
                         │        └──────► 401 Unauthorized
                         │
                         ▼
                    ┌─────────────────┐
                    │ Call LLM agent  │
                    │ (5 steps)       │
                    └────┬────────┬───┘
                    OK   │        │  ERROR
                         │        └──────► 400 Bad Request
                         │
                         ▼
                    ┌─────────────────┐
                    │ Is answer       │
                    │ confident?      │
                    └────┬────────┬───┘
                    YES  │        │  NO
                         │        │
                    ┌────┘        └─────┐
                    │                   │
                    ▼                   ▼
            200 OK with       200 OK with
          HIGH confidence   MEDIUM/LOW confidence
```

---

**These diagrams provide complete visual reference for the system architecture, flows, and decision patterns.**

All diagrams are text-based for clarity and can be rendered or printed easily.

---
