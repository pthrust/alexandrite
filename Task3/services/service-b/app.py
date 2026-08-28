from fastapi import FastAPI
from datetime import datetime
import os

from opentelemetry import trace
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter as OTLPHTTPExporter
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter as OTLPGRPCExporter

def _configure_tracing():
    protocol = os.getenv("OTEL_EXPORTER_OTLP_PROTOCOL", "grpc").lower()
    service_name = os.getenv("OTEL_SERVICE_NAME", "service-b")
    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource)

    if protocol.startswith("http"):
        endpoint = os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
                             os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://simplest-collector:4318"))
        if not endpoint.endswith("/v1/traces"):
            endpoint = endpoint.rstrip("/") + "/v1/traces"
        exporter = OTLPHTTPExporter(endpoint=endpoint)
    else:
        endpoint = os.getenv("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
                             os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "http://simplest-collector:4317"))
        exporter = OTLPGRPCExporter(endpoint=endpoint)

    span_processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(span_processor)
    trace.set_tracer_provider(provider)

app = FastAPI(title="service-b")

_configure_tracing()
FastAPIInstrumentor.instrument_app(app)

@app.get("/pong")
def do_work():
  tracer = trace.get_tracer(__name__)
  with tracer.start_as_current_span("service-b-work"):
    return {
      "service": "service-b", "message": "p0ng", "ts": datetime.utcnow().isoformat() + "Z"
    }
