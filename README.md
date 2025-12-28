# Shopify AI Analytics System

A production-grade **2-service microarchitecture** for AI-powered Shopify store analytics using LLM-driven intent detection, query generation, and business insights.

## 🎯 What This Does

Converts natural language business questions into ShopifyQL queries and returns actionable insights:

```
Q: "What are my top 5 products this week?"
A: "Widget A leads with $5,200 revenue from 42 orders, up 15% from last week."
```

**Process:**
1. User asks question via REST API
2. LLM detects intent (sales/inventory/customers)
3. Agent plans data retrieval strategy
4. Generates valid ShopifyQL query
5. Executes against Shopify Admin API
6. Converts results to business-friendly explanation

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    CLIENT APPLICATION                        │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────▼───────────────┐
        │   RAILS API GATEWAY (3000)   │
        │  - OAuth Flow                │
        │  - Token Management          │
        │  - Request Validation        │
        │  - Response Formatting       │
        └──────────────┬────────────────┘
                       │
        ┌──────────────▼──────────────────────┐
        │  PYTHON AI SERVICE (8000)           │
        │  ┌──────────────────────────────┐   │
        │  │ 5-STEP AGENTIC PIPELINE      │   │
        │  ├──────────────────────────────┤   │
        │  │ 1️⃣ Intent Detection          │   │
        │  │ 2️⃣ Planning                  │   │
        │  │ 3️⃣ Query Generation          │   │
        │  │ 4️⃣ Validation & Execution    │   │
        │  │ 5️⃣ Explanation               │   │
        │  └──────────────────────────────┘   │
        │  ┌──────────────────────────────┐   │
        │  │ LLM: OpenAI GPT-4            │   │
        │  └──────────────────────────────┘   │
        └──────────────┬───────────────────────┘
                       │
        ┌──────────────▼──────────────┐
        │   SHOPIFY ADMIN API         │
        │   (GraphQL Endpoint)        │
        └─────────────────────────────┘

SUPPORTING SERVICES:
├─ PostgreSQL (Token + Cache Storage)
├─ Redis (Queue + Session Management)
└─ OpenAI (LLM Orchestration)
```

## 📁 Project Structure

```
Shopify\ ai\ Analytics/
├── rails_api/                          # REST API Gateway
│   ├── app/
│   │   ├── controllers/api/v1/
│   │   │   ├── questions_controller.rb   # Main analytics endpoint
│   │   │   └── oauth_controller.rb       # OAuth flow
│   │   ├── models/
│   │   │   ├── shop.rb                   # Store model
│   │   │   ├── shopify_token.rb          # Encrypted token storage
│   │   │   └── query_cache.rb            # Result caching
│   │   └── services/
│   │       ├── shopify_oauth_service.rb  # OAuth orchestration
│   │       └── python_agent_service.rb   # Python service client
│   ├── config/routes.rb                # API routes
│   ├── Gemfile                         # Ruby dependencies
│   ├── Dockerfile                      # Docker configuration
│   └── .env.example                    # Environment template
│
├── python_service/                     # AI Service (FastAPI)
│   ├── app/
│   │   ├── main.py                     # FastAPI entry point
│   │   ├── agent/                      # 5-Step Pipeline
│   │   │   ├── orchestrator.py         # Coordinate all steps
│   │   │   ├── intent_detector.py      # Step 1: Intent classification
│   │   │   ├── planner.py              # Step 2: Strategy planning
│   │   │   ├── query_generator.py      # Step 3: Query generation
│   │   │   ├── query_validator.py      # Step 4: Validation & execution
│   │   │   └── explainer.py            # Step 5: Business explanation
│   │   ├── llm/
│   │   │   ├── client.py               # OpenAI wrapper
│   │   │   └── prompts.py              # System & user prompts
│   │   ├── shopify/
│   │   │   ├── client.py               # Shopify GraphQL client
│   │   │   └── queries.py              # Pre-built query templates
│   │   └── models/
│   │       └── schemas.py              # Pydantic validation schemas
│   ├── tests/
│   │   └── test_agent.py               # Integration tests
│   ├── requirements.txt                # Python dependencies
│   ├── Dockerfile                      # Docker configuration
│   └── .env.example                    # Environment template
│
├── docker-compose.yml                  # Multi-service orchestration
├── SYSTEM_DOCUMENTATION.md             # Detailed technical docs
├── QUICK_START.md                      # Setup & run guide
└── README.md                           # This file
```

## 🚀 Quick Start

### Prerequisites
- Docker & Docker Compose
- OpenAI API key
- Shopify API credentials

### 1. Setup
```bash
cd "Shopify ai Analytics"

# Copy environment templates
cp rails_api/.env.example rails_api/.env
cp python_service/.env.example python_service/.env

# Add your credentials
vim rails_api/.env
vim python_service/.env
```

### 2. Launch
```bash
docker-compose up --build
```

### 3. Connect Store
```bash
curl -X GET "http://localhost:3000/api/v1/oauth/authorize?shop=yourstore.myshopify.com"
```

### 4. Ask Questions
```bash
curl -X POST http://localhost:3000/api/v1/questions \
  -H "Content-Type: application/json" \
  -d '{
    "store_id": "yourstore.myshopify.com",
    "question": "Top 5 products by revenue this week?"
  }'
```

## 💡 Key Features

### 1. Intent Detection
- Automatically classifies questions: SALES / INVENTORY / CUSTOMERS / PRODUCTS
- Extracts context: timeframe, product scope, metrics
- Detects ambiguity and asks for clarification

### 2. Smart Query Generation
- LLM generates syntactically correct ShopifyQL
- Automatic validation and fallback queries
- Handles edge cases: empty results, timeout, rate limits

### 3. Business-Friendly Explanations
- Converts raw data to actionable insights
- Includes metrics, comparisons, trends
- Confidence scoring for accuracy assessment

### 4. Security
- Encrypted token storage (AES-256-GCM)
- OAuth 2.0 authentication with Shopify
- Input validation & SQL injection prevention
- Audit logging for all requests

### 5. Scalability
- Redis caching for frequent queries
- Async background processing (Sidekiq)
- Rate limiting and exponential backoff
- Connection pooling for databases

## 🔄 5-Step Agentic Workflow

### STEP 1: Intent Detection
```python
Question: "Top products this week?"
LLM Output: {
  "intent": "sales",
  "confidence": 0.95,
  "timeframe": "last_7_days",
  "keywords": ["revenue", "products"]
}
```

### STEP 2: Planning
```python
LLM Plans: {
  "tables": ["orders", "order_items"],
  "metrics": ["revenue", "order_count"],
  "grouping": ["product_id"],
  "filters": {"created_at": "LAST_7_DAYS"}
}
```

### STEP 3: Query Generation
```python
LLM Generates: """
SELECT
  product_title,
  SUM(gross_sales) as revenue,
  COUNT(DISTINCT order_id) as orders
FROM order_items
WHERE created_at >= DATE_ADD(CURRENT_DATE(), INTERVAL -7 DAY)
GROUP BY product_title
ORDER BY revenue DESC
LIMIT 10
"""
```

### STEP 4: Validation & Execution
```python
- Validate SQL syntax
- Execute against Shopify API
- Handle errors with fallback query
- Cache successful results
```

### STEP 5: Explanation
```python
Answer: "Your top product is Widget A with $5,200 revenue 
         this week, representing 35% of total sales and up 
         15% from last week. Recommend increasing stock."

Confidence: HIGH
```

## 📊 Example Queries

Pre-built templates for:
- **Top selling products** → revenue ranking
- **Sales by day** → daily trend analysis
- **Low stock alerts** → inventory management
- **Repeat customers** → customer lifetime value
- **Conversion rates** → funnel analysis

View all in: `python_service/app/shopify/queries.py`

## 🛡️ Error Handling

Gracefully handles:
- ✅ Ambiguous questions → ask for clarification
- ✅ Empty results → suggest filter adjustments
- ✅ Query failures → fallback to simpler query
- ✅ Rate limits → exponential backoff
- ✅ Token expiration → prompt re-authorization
- ✅ LLM unavailable → degrade gracefully

## 📝 API Reference

### POST /api/v1/questions
Analyze a business question.

**Request:**
```json
{
  "store_id": "mystore.myshopify.com",
  "question": "What are my top products?"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "answer": "Widget A is your top product with $5,200 revenue...",
    "confidence": "high",
    "metadata": {
      "intent": "sales",
      "execution_time_ms": 1250,
      "data_points_analyzed": 42,
      "reasoning": "Based on order data from the past 7 days"
    }
  }
}
```

### GET /api/v1/oauth/authorize
Start OAuth flow.

**Query Params:**
- `shop` - Store domain (e.g., mystore.myshopify.com)

### GET /api/v1/oauth/callback
OAuth callback (handled automatically).

## 📋 Configuration

### Environment Variables

**Rails API:**
```bash
SHOPIFY_API_KEY=xxx
SHOPIFY_API_SECRET=xxx
ENCRYPTION_KEY=xxx            # 32-byte base64-encoded
PYTHON_SERVICE_URL=http://...
PYTHON_SERVICE_SECRET=xxx
```

**Python Service:**
```bash
OPENAI_API_KEY=sk-xxx
PYTHON_SERVICE_SECRET=xxx
```

See `.env.example` files for complete reference.

## 🧪 Testing

```bash
# Run Python tests
docker-compose exec python_service pytest tests/

# Run Rails tests
docker-compose exec rails_api bundle exec rspec spec/

# View logs
docker-compose logs -f
```

## 📈 Monitoring & Observability

Track:
- Intent detection accuracy
- Query success rate
- LLM costs & token usage
- Shopify API rate limit usage
- End-to-end latency
- Cache hit rate

## 🚢 Deployment

### Docker
```bash
docker build -t shopify-analytics-ai .
docker push your-registry/shopify-analytics-ai:latest
```

### Kubernetes
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shopify-analytics-ai
spec:
  replicas: 2
  # ... (see k8s deployment guide)
```

### Heroku (Rails)
```bash
git push heroku main
heroku run rails db:migrate
```

## 🔒 Security

- ✅ Encrypted token storage
- ✅ OAuth 2.0 authentication
- ✅ CORS validation
- ✅ Rate limiting
- ✅ SQL injection prevention
- ✅ Input validation
- ✅ Audit logging
- ✅ No token logging

## 🤝 Contributing

1. Fork the repo
2. Create feature branch (`git checkout -b feature/amazing`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing`)
5. Open Pull Request

## 📚 Documentation

- **SYSTEM_DOCUMENTATION.md** - Detailed technical reference
- **QUICK_START.md** - Setup and deployment guide
- **Inline code comments** - Implementation details
- **Test cases** - Usage examples

## 🐛 Troubleshooting

**Service won't start?**
```bash
docker-compose logs --tail=50
```

**Token validation failed?**
```bash
# Regenerate Shopify credentials and re-run OAuth
```

**LLM costs too high?**
```bash
# Check query frequency → implement caching
# Use lower model tier → gpt-3.5-turbo
# Batch similar questions
```

## 📞 Support

- 📖 Check documentation files
- 🔍 Review error logs
- 💬 Check test cases for usage examples

## 📄 License

Proprietary - Shopify Analytics System

## 🙏 Acknowledgments

Built with:
- FastAPI - Python web framework
- Rails 7 - Ruby framework
- OpenAI GPT-4 - LLM orchestration
- PostgreSQL - Persistent storage
- Redis - Caching & queuing

---

**Status:** Production-Ready  
**Last Updated:** December 2024  
**Version:** 1.0.0

**Ready to start?** → `docker-compose up --build`
