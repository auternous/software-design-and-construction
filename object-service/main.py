from fastapi import FastAPI
from prometheus_client import Counter, Histogram
import time
import random
import uvicorn
from prometheus_client import make_asgi_app


app = FastAPI(title="Object Service")

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

REQUESTS = Counter('object_requests_total', 'Object requests', ['method'])
RESPONSE_TIME = Histogram('object_response_seconds', 'Response time')

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.get("/objects/{object_id}")
async def get_object(object_id: int):
    with RESPONSE_TIME.time():
        REQUESTS.labels(method='GET').inc()
        time.sleep(random.uniform(2.0, 3.0))  # Медленный сервис
        return {
            "id": object_id,
            "service": "object-service",
            "status": "active",
            "response_time": 2.5
        }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
