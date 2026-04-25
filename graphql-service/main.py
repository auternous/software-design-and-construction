import os
import json
import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import Response
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
import time

app = FastAPI()

REQUESTS = Counter("graphql_requests_total", "Total GraphQL requests", ["method", "backend"])

@app.get("/health")
async def health():
    return {"status": "healthy"}

@app.post("/graphql")
async def graphql_endpoint(request: Request):
    body = await request.body()
    data = json.loads(body)

    backend_id = os.getenv("HOSTNAME", "unknown").split("-")[-1]
    REQUESTS.labels(method="POST", backend=backend_id).inc()

    return {
        "data": {
            "hello": f"GraphQL работает! backend{backend_id}",
            "backend_id": backend_id
        }
    }

@app.get("/metrics")
async def metrics():
    time.sleep(0.5)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=4000)