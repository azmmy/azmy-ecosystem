"""
Message Broker - وسيط الرسائل المعزول
يدير نشر واشتراك الرسائل داخلياً بشكل آمن وآمن للمسارات المتعددة.
Zero external dependencies.
"""
import queue
import threading
from typing import Any, Dict
from dataclasses import dataclass, field
from datetime import datetime

@dataclass
class Message:
    topic: str
    payload: Any
    timestamp: datetime = field(default_factory=datetime.now)

class MessageBroker:
    def __init__(self):
        self._queues: Dict[str, queue.Queue] = {}
        self._lock = threading.Lock()

    def subscribe(self, topic: str) -> queue.Queue:
        with self._lock:
            if topic not in self._queues:
                self._queues[topic] = queue.Queue()
            return self._queues[topic]

    def publish(self, topic: str, payload: Any) -> bool:
        with self._lock:
            if topic not in self._queues:
                self._queues[topic] = queue.Queue()
        try:
            self._queues[topic].put_nowait(Message(topic=topic, payload=payload))
            return True
        except queue.Full:
            return False

    def get_stats(self) -> Dict[str, int]:
        with self._lock:
            return {topic: q.qsize() for topic, q in self._queues.items()}
