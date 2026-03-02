from celery import Celery
import os

broker = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
app = Celery(
    "backend",
    broker=broker,
    backend=broker,
    include=["backend.tasks.process_video"],
)
app.conf.task_serializer = "json"
app.conf.accept_content = ["json"]
app.conf.result_serializer = "json"
