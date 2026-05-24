import asyncio
import json
import logging
from aiokafka import AIOKafkaConsumer
from typing import List, Callable

logger = logging.getLogger("KafkaService")

class KafkaConsumerService:
    def __init__(self, topics: List[str], bootstrap_servers: str, callback: Callable):
        self.topics = topics
        self.bootstrap_servers = bootstrap_servers
        self.callback = callback
        self.consumer = None
        self.running = False

    async def start(self):
        self.consumer = AIOKafkaConsumer(
            *self.topics,
            bootstrap_servers=self.bootstrap_servers,
            group_id="dashboard_group",
            auto_offset_reset="latest" # We only care about live updates for dashboard
        )
        await self.consumer.start()
        self.running = True
        asyncio.create_task(self.consume())
        logger.info(f"Kafka Consumer started for topics: {self.topics}")

    async def consume(self):
        try:
            async for msg in self.consumer:
                if not self.running: break
                
                try:
                    data = json.loads(msg.value.decode('utf-8'))
                    topic = msg.topic
                    # Enrich with topic if needed
                    data['source_topic'] = topic
                    
                    await self.callback(data)
                except Exception as e:
                    logger.error(f"Error parsing message: {e}")
        except Exception as e:
            logger.error(f"Kafka Consumer Error: {e}")
        finally:
            await self.consumer.stop()

    async def stop(self):
        self.running = False
        if self.consumer:
            await self.consumer.stop()
