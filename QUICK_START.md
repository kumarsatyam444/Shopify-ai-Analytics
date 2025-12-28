# Quick Start Guide - Shopify AI Analytics System

## Prerequisites

- Docker & Docker Compose
- OpenAI API key
- Shopify API credentials

## 1. Clone & Setup

```bash
cd /path/to/Shopify\ ai\ Analytics

# Copy environment files
cp rails_api/.env.example rails_api/.env
cp python_service/.env.example python_service/.env
```

## 2. Configure Environment Variables

### rails_api/.env
```bash
RAILS_ENV=development
SECRET_KEY_BASE=$(openssl rand -hex 32)
SHOPIFY_API_KEY=your-shopify-key
SHOPIFY_API_SECRET=your-shopify-secret
ENCRYPTION_KEY=$(openssl rand -base64 32)
PYTHON_SERVICE_SECRET=$(openssl rand -hex 32)
```

### python_service/.env
```bash
OPENAI_API_KEY=sk-your-openai-key
PYTHON_SERVICE_SECRET=same-as-above
```

## 3. Start Services

```bash
docker-compose up --build
```

This starts:
- PostgreSQL (port 5432)
- Redis (port 6379)
- Rails API (port 3000)
- Python Service (port 8000)

## 4. Initialize Database

```bash
docker-compose exec rails_api bundle exec rake db:create db:migrate
```

## 5. Test the System

### Step A: OAuth Flow (Connect Store)
```bash
curl -X GET "http://localhost:3000/api/v1/oauth/authorize?shop=yourstore.myshopify.com"
```

This redirects to Shopify. After authorization, store token is saved.

### Step B: Ask a Question
```bash
curl -X POST http://localhost:3000/api/v1/questions \
  -H "Content-Type: application/json" \
  -d '{
    "store_id": "yourstore.myshopify.com",
    "question": "What are my top 5 products by revenue?"
  }'
```

**Expected Response:**
```json
{
  "success": true,
  "data": {
    "answer": "Your top product is Widget A with $5,200 revenue this week.",
    "confidence": "high",
    "metadata": {
      "intent": "sales",
      "execution_time_ms": 1250,
      "data_points_analyzed": 42
    }
  }
}
```

## 6. Monitor Logs

```bash
# Python service logs
docker-compose logs -f python_service

# Rails API logs
docker-compose logs -f rails_api

# All logs
docker-compose logs -f
```

## 7. Health Checks

```bash
# Rails API
curl http://localhost:3000/api/v1/health

# Python Service
curl http://localhost:8000/health
```

## Common Questions

### Q: How do I get a Shopify API key?

1. Go to https://shopify.dev
2. Create app → Custom app
3. Get API key and secret
4. Add to .env

### Q: How much does OpenAI cost?

GPT-4 Turbo: ~$0.01-0.03 per query
Estimated cost: $0.50-$1.50/month for average store

### Q: Can I use a different LLM?

Yes! Modify `python_service/app/llm/client.py` to use Claude, Llama, etc.

### Q: How do I add custom queries?

Add to `python_service/app/shopify/queries.py`:
```python
CUSTOM_QUERY = """
SELECT ... FROM orders ...
"""
```

## Deployment

### AWS
```bash
# Push to ECR
aws ecr get-login-password | docker login --username AWS --password-stdin <account-id>.dkr.ecr.us-east-1.amazonaws.com
docker tag shopify-analytics:latest <ecr-uri>:latest
docker push <ecr-uri>:latest
```

### Heroku (Rails only)
```bash
heroku create shopify-analytics-api
git push heroku main
```

## Support

Check logs for errors:
```bash
docker-compose logs --tail=50
```

Review SYSTEM_DOCUMENTATION.md for detailed information.

---

**Ready?** Start with: `docker-compose up --build`
