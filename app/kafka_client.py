import json
from aiokafka import AIOKafkaProducer
from app.config import settings

class KafkaProducerWrapper:
    """
    Wrapper assíncrono para o AIOKafkaProducer do aiokafka.
    """
    def __init__(self):
        self.producer = None

    async def start(self) -> None:
        try:
            self.producer = AIOKafkaProducer(
                bootstrap_servers=settings.kafka_bootstrap_servers,
                value_serializer=lambda v: json.dumps(v).encode("utf-8")
            )
            await self.producer.start()
            print(f"[Kafka] Produtor iniciado com sucesso em: {settings.kafka_bootstrap_servers}")
        except Exception as e:
            print(f"[Kafka - Erro] Falha ao iniciar produtor: {e}")
            raise e

    async def publish_order_event(self, order_data: dict) -> None:
        """
        Publica um evento detalhado informando a criação do pedido para consumo por outros sistemas.
        """
        if not self.producer:
            raise RuntimeError("[Kafka] Produtor não iniciado. Chame start() primeiro.")

        key = str(order_data.get("id")).encode("utf-8")
        
        # Envia e espera a confirmação
        await self.producer.send_and_wait(
            topic=settings.kafka_topic,
            value=order_data,
            key=key
        )
        print(f"[Kafka] Evento publicado no tópico {settings.kafka_topic} para o pedido {order_data.get('id')}")

    async def stop(self) -> None:
        if self.producer:
            await self.producer.stop()
            print("[Kafka] Produtor parado.")

# Instância única do produtor Kafka
kafka_producer = KafkaProducerWrapper()
