# API Reference & Quick Guide

## Rails API (Port 3000)

### 1. OAuth Authorization

**Endpoint:** `GET /api/v1/oauth/authorize`

**Purpose:** Start Shopify OAuth flow

**Query Parameters:**
```
shop = yourstore.myshopify.com  (required)
```

**Example:**
```bash
curl -X GET "http://localhost:3000/api/v1/oauth/authorize?shop=mystore.myshopify.com"
```

**Response:** Redirects to Shopify OAuth screen

---

### 2. OAuth Callback

**Endpoint:** `GET /api/v1/oauth/callback`

**Purpose:** Handle OAuth response from Shopify

**Query Parameters:**
```
code   = authorization code from Shopify
shop   = store domain
state  = CSRF protection token
```

**Response (Success):**
```json
{
  "success": true,
  "message": "Store connected successfully",
  "data": {
    "shop_domain": "mystore.myshopify.com",
    "shop_id": 123
  }
}
```

**Response (Error):**
```json
{
  "success": false,
  "error": {
    "message": "Authentication failed",
    "timestamp": "2024-12-26T10:30:00Z"
  }
}
```

---

### 3. Analyze Question

**Endpoint:** `POST /api/v1/questions`

**Authentication:** Store connection required (via OAuth)

**Request Headers:**
```
Content-Type: application/json
```

**Request Body:**
```json
{
  "store_id": "mystore.myshopify.com",
  "question": "What are my top 5 products this week?"
}
```

**Request Validation:**
- `store_id`: Required, valid Shopify domain
- `question`: Required, 3-500 characters

**Response (Success):**
```json
{
  "success": true,
  "data": {
    "answer": "Your top product is Widget A with $5,200 revenue from 42 orders this week, up 15% from last week.",
    "confidence": "high",
    "metadata": {
      "intent": "sales",
      "intent_confidence": 0.95,
      "execution_time_ms": 1250,
      "data_points_analyzed": 42,
      "query": "SELECT product_title, SUM(revenue) FROM order_items WHERE created_at >= ...",
      "reasoning": "Based on order data analysis from the past 7 days",
      "key_insight": "Widget A leads by 36% margin over Widget B",
      "recommendations": [
        "Increase stock for Widget A",
        "Feature Widget A in promotions"
      ],
      "data_quality_notes": "Results based on 42 complete orders"
    }
  }
}
```

**Response (Ambiguous Question):**
```json
{
  "success": true,
  "data": {
    "answer": "I need clarification: Could you specify a timeframe? (last 7 days, this month, last quarter)",
    "confidence": "low",
    "metadata": {
      "intent": "unknown",
      "intent_confidence": 0.45,
      "requires_clarification": true
    }
  }
}
```

**Response (No Data):**
```json
{
  "success": true,
  "data": {
    "answer": "No data found for your question. Try extending your time range or removing product filters.",
    "confidence": "low",
    "metadata": {
      "intent": "sales",
      "data_quality_notes": "Empty result set",
      "data_points_analyzed": 0
    }
  }
}
```

**Error Responses:**

| Status | Error | Cause |
|--------|-------|-------|
| 400 | Bad Request | Invalid parameters |
| 401 | Unauthorized | Invalid/expired token |
| 404 | Not Found | Store not found |
| 504 | Gateway Timeout | LLM service too slow |
| 500 | Internal Server Error | Unexpected error |

**Example:**
```bash
curl -X POST http://localhost:3000/api/v1/questions \
  -H "Content-Type: application/json" \
  -d '{
    "store_id": "mystore.myshopify.com",
    "question": "How much revenue did I make this week?"
  }'
```

---

### 4. Health Check

**Endpoint:** `GET /api/v1/health`

**Purpose:** Verify API is running

**Response:**
```json
{
  "status": "healthy",
  "service": "rails_api",
  "timestamp": "2024-12-26T10:30:00Z"
}
```

**Example:**
```bash
curl http://localhost:3000/api/v1/health
```

---

## Python AI Service (Port 8000)

### 1. Analyze Question

**Endpoint:** `POST /analyze`

**Authentication:** Bearer token required

**Request Headers:**
```
Content-Type: application/json
Authorization: Bearer {PYTHON_SERVICE_SECRET}
```

**Request Body:**
```json
{
  "store_id": "mystore.myshopify.com",
  "question": "What are my slowest selling products?",
  "shopify_token": "shpat_xxxxxxxxxxxx"
}
```

**Response:**
```json
{
  "answer": "Your slowest selling products are...",
  "confidence": "high",
  "data": [
    {
      "product": "Slow Product A",
      "orders_per_month": 2,
      "revenue": 100
    }
  ],
  "metadata": {
    "intent": "products",
    "execution_time_ms": 1250,
    "data_points_analyzed": 152,
    "reasoning": "Analyzed last 90 days of order data"
  }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_secret_key" \
  -d '{
    "store_id": "mystore.myshopify.com",
    "question": "What products are low on stock?",
    "shopify_token": "shpat_..."
  }'
```

---

### 2. Health Check

**Endpoint:** `GET /health`

**Response:**
```json
{
  "status": "healthy",
  "service": "shopify-analytics-ai",
  "timestamp": "2024-12-26T10:30:00Z"
}
```

**Example:**
```bash
curl http://localhost:8000/health
```

---

## Question Types & Examples

### Sales Questions
```
"What are my top 5 products by revenue?"
"How much revenue did I make this week?"
"Which products have the highest sales?"
"Show me sales trends for the last 30 days"
"What's my average order value?"
```

### Inventory Questions
```
"Which items are low on stock?"
"What's my inventory turnover rate?"
"Which products are running out?"
"Show me products with critical inventory"
"What's the stock percentage for my products?"
```

### Customer Questions
```
"Who are my best customers?"
"How many repeat customers do I have?"
"What's my customer lifetime value?"
"Show me new customer growth"
"Which customer segment spends the most?"
```

### Product Questions
```
"Which products are struggling?"
"What's my product performance this month?"
"Compare product growth rates"
"Show me slow-moving inventory"
```

### Conversion Questions
```
"What's my conversion rate?"
"How is my average order value trending?"
"Show me my funnel metrics"
```

---

## Response Format

### Successful Response
```json
{
  "success": true,
  "data": {
    "answer": "...",           // Human-friendly explanation
    "confidence": "high",      // high | medium | low
    "metadata": {
      "intent": "sales",       // Intent classification
      "execution_time_ms": 1250, // Request duration
      "data_points_analyzed": 42, // Data rows processed
      "query": "SELECT...",    // Generated ShopifyQL
      "reasoning": "...",      // How we reached conclusion
      "key_insight": "...",    // Main finding
      "recommendations": []    // Actionable next steps
    }
  }
}
```

### Error Response
```json
{
  "error": "Authentication failed",
  "code": "AUTH_ERROR",
  "details": "Invalid Shopify token",
  "timestamp": "2024-12-26T10:30:00Z"
}
```

---

## Authentication

### For Rails API
- No direct authentication needed
- Store must be connected via OAuth first
- Token is retrieved from database

### For Python Service
- Authorization header: `Bearer {PYTHON_SERVICE_SECRET}`
- Environment variable: `PYTHON_SERVICE_SECRET`
- Token validation on every request

**Example:**
```bash
Authorization: Bearer sk_live_abc123xyz789
```

---

## Error Codes

| Code | Status | Meaning | Action |
|------|--------|---------|--------|
| 400 | Bad Request | Invalid input | Check parameters |
| 401 | Unauthorized | Bad credentials | Reconnect via OAuth |
| 404 | Not Found | Store doesn't exist | Create store |
| 429 | Too Many Requests | Rate limited | Wait and retry |
| 503 | Service Unavailable | LLM down | Wait or retry |
| 504 | Gateway Timeout | Request too slow | Simplify question |

---

## Rate Limits

- **Default**: 100 requests per hour per store
- **Headers**: `X-RateLimit-Limit`, `X-RateLimit-Remaining`
- **Strategy**: Exponential backoff recommended

---

## Common Workflows

### 1. First-Time User
```bash
# Step 1: Connect store
curl "http://localhost:3000/api/v1/oauth/authorize?shop=mystore.myshopify.com"
# → User authorizes on Shopify

# Step 2: Ask question
curl -X POST http://localhost:3000/api/v1/questions \
  -d '{
    "store_id": "mystore.myshopify.com",
    "question": "How much did I sell this week?"
  }'
```

### 2. Ambiguous Question Handling
```bash
# Initial question is ambiguous
curl -X POST ... -d '{"store_id": "...", "question": "How are my sales?"}'
# Response: "Need clarification: What timeframe? Last 7 days, month, or quarter?"

# Follow-up with clarification
curl -X POST ... -d '{"store_id": "...", "question": "How are my sales this week?"}'
# Response: Detailed analysis
```

### 3. No Data Scenario
```bash
# Question returns no results
curl -X POST ... -d '{"store_id": "...", "question": "Sales for year 2020?"}'
# Response: "No data found. Try extending your range or checking your filters."

# Retry with broader timeframe
curl -X POST ... -d '{"store_id": "...", "question": "Sales for 2023?"}'
# Response: Successful
```

---

## Configuration

### Environment Variables Needed

**Rails**
```bash
SHOPIFY_API_KEY=your_key
SHOPIFY_API_SECRET=your_secret
PYTHON_SERVICE_URL=http://localhost:8000
PYTHON_SERVICE_SECRET=your_secret
ENCRYPTION_KEY=base64_encoded_32_byte_key
```

**Python**
```bash
OPENAI_API_KEY=sk-...
PYTHON_SERVICE_SECRET=your_secret
```

---

## Testing the API

### Test OAuth Flow
```bash
# 1. Get authorization
curl "http://localhost:3000/api/v1/oauth/authorize?shop=test.myshopify.com"

# 2. Manual callback after user authorizes
# (Usually handled by browser redirect)
```

### Test Questions
```bash
# Sales question
curl -X POST http://localhost:3000/api/v1/questions \
  -H "Content-Type: application/json" \
  -d '{
    "store_id": "mystore.myshopify.com",
    "question": "What are my top products?"
  }'

# Inventory question
curl -X POST http://localhost:3000/api/v1/questions \
  -H "Content-Type: application/json" \
  -d '{
    "store_id": "mystore.myshopify.com",
    "question": "Which items are low on stock?"
  }'
```

### Test Health
```bash
# Rails health
curl http://localhost:3000/api/v1/health

# Python health
curl http://localhost:8000/health
```

---

## Response Time Benchmarks

| Operation | Duration | Notes |
|-----------|----------|-------|
| Intent Detection | ~150ms | LLM call |
| Planning | ~100ms | LLM call |
| Query Generation | ~120ms | LLM call |
| Validation | ~50ms | LLM + syntax check |
| Shopify Query | ~200ms | API call |
| Explanation | ~100ms | LLM call |
| **Total** | **~800ms** | End-to-end |

---

## Support & Resources

### Documentation
- `README.md` - Overview
- `QUICK_START.md` - Setup
- `SYSTEM_DOCUMENTATION.md` - Complete reference
- `ARCHITECTURE_DIAGRAMS.md` - Visual guides

### Health Checks
```bash
# Check all services
docker-compose exec rails_api curl http://localhost:3000/api/v1/health
docker-compose exec python_service curl http://localhost:8000/health
docker-compose exec postgres psql -U user -d db -c "SELECT 1"
docker-compose exec redis redis-cli PING
```

### Common Issues
1. **401 Unauthorized** → Reconnect store via OAuth
2. **504 Gateway Timeout** → LLM is slow, try simpler question
3. **400 Bad Request** → Check question format and parameters
4. **Service unavailable** → Check if services are running

---

**For more information, see complete documentation files.**
