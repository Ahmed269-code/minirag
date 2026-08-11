from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
import time

#define metrics
REQUEST_COUNT = Counter("http_requests_total", "Total Number of HTTP Requests", ["method", "endpoint", "status"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "HTTP Requests Latency in seconds", ["method", "endpoint"])\

class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.time()
        
        #process the request
        response = await call_next(request) # processes the incoming request and returns a response

        # Record metrics after request is processed
        duration = time.time() - start_time
        endpoint = request.url.path

        #update metrics
        REQUEST_COUNT.labels(method=request.method, endpoint=endpoint, status=response.status_code).inc() # inc increments the counter by 1
        REQUEST_LATENCY.labels(method=request.method, endpoint=endpoint).observe(duration) # observe records the duration of the request

        return response

def setup_metrics(app: FastAPI):
    """
    Setup Prometheus metrics middleware and endpoint
    """
    # Add Prometheus middleware
    app.add_middleware(PrometheusMiddleware) # each request will pass through this middleware

    @app.get("/TrhBVe_m5gg2002_E5VVqS", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)        





