from fastapi import FastAPI
from prometheus_client import Counter, Histogram, make_asgi_app, generate_latest
from fastapi.responses import Response
import time
import uvicorn
import os

app = FastAPI(title="User Service")
metrics_app = make_asgi_app()

# Метрики
REQUESTS = Counter('user_requests_total', 'Total user requests', ['method'])
RESPONSE_TIME = Histogram('user_response_seconds', 'Response time')

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/users/{user_id}")
async def get_user(user_id: int):
    with RESPONSE_TIME.time():
        REQUESTS.labels(method='GET').inc()
        time.sleep(0.1)  
        return {
            "id": user_id, 
            "service": "user-service", 
            "status": "active",
            "response_time": 0.1
        }

app.mount("/metrics", metrics_app)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
