import asyncio
import json
import logging
from typing import Dict, AsyncGenerator
from src.core.schemas import AnalysisJobStatus

logger = logging.getLogger(__name__)

class JobEventManager:
    """
    Manages in-memory event queues for SSE (Server-Sent Events) for each job.
    Subscriptions are handled per job_id.
    """
    _instance = None
    _queues: Dict[str, list[asyncio.Queue]] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(JobEventManager, cls).__new__(cls)
        return cls._instance

    async def subscribe(self, job_id: str) -> AsyncGenerator[str, None]:
        """
        Subscribes to events for a specific job_id.
        Yields events as SSE-formatted strings.
        """
        queue = asyncio.Queue()
        if job_id not in self._queues:
            self._queues[job_id] = []
        self._queues[job_id].append(queue)
        
        logger.info(f"New SSE subscription for job: {job_id}. Total subscribers: {len(self._queues[job_id])}")
        
        try:
            # Send initial connection event
            yield self._format_event("connected", {"status": "ok"})
            
            while True:
                event_data = await queue.get()
                yield event_data
                queue.task_done()
        except asyncio.CancelledError:
            logger.info(f"SSE subscription cancelled for job: {job_id}")
        finally:
            if job_id in self._queues and queue in self._queues[job_id]:
                self._queues[job_id].remove(queue)
                if not self._queues[job_id]:
                    del self._queues[job_id]

    async def publish(self, job_id: str, event_type: str, data: dict):
        """
        Publishes an event to all subscribers of a specific job_id.
        """
        if job_id not in self._queues:
            return

        formatted_event = self._format_event(event_type, data)
        
        for queue in self._queues[job_id]:
            await queue.put(formatted_event)

    def _format_event(self, event_type: str, data: dict) -> str:
        """Formats data into a standard SSE string."""
        return f"event: {event_type}\ndata: {json.dumps(data)}\n\n"

# Global singleton
event_manager = JobEventManager()
