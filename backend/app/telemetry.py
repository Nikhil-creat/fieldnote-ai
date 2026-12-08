import os

def setup(app):
    """Optional OpenTelemetry tracing. Enabled when OTEL_EXPORTER_OTLP_ENDPOINT is set and requirements-obs.txt is installed."""
    if not os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT"): return False
    try:
        from opentelemetry import trace
        from opentelemetry.sdk.trace import TracerProvider
        from opentelemetry.sdk.trace.export import BatchSpanProcessor
        from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
    except ImportError:
        return False
    p = TracerProvider(); p.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(p); FastAPIInstrumentor.instrument_app(app)
    return True
