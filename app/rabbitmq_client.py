import json
import aio_pika
from app.config import settings

class RabbitMQProducer:
    """
    Produtor assíncrono para o RabbitMQ usando aio-pika.
    """
    def __init__(self):
        self.connection = None
        self.channel = None

    async def connect(self) -> None:
        try:
            self.connection = await aio_pika.connect_robust(settings.rabbitmq_url)
            self.channel = await self.connection.channel()
            # Garante que a fila existe
            await self.channel.declare_queue(settings.rabbitmq_queue, durable=True)
            print(f"[RabbitMQ] Conectado e canal declarado para a fila: {settings.rabbitmq_queue}")
        except Exception as e:
            print(f"[RabbitMQ - Erro] Falha ao conectar no RabbitMQ: {e}")
            raise e

    async def publish_order_notification(self, order_id: str, status: str) -> None:
        """
        Publica uma mensagem mínima para identificar o pedido criado, conforme os requisitos.
        """
        if not self.channel:
            raise RuntimeError("[RabbitMQ] Não conectado. Chame connect() primeiro.")
        
        payload = {
            "pedido_id": order_id,
            "status": status,
            "timestamp_evento": aio_pika.Message
        }
        
        # Simplifica a mensagem para apenas o ID e Status, ou o que for necessário
        message_data = {
            "id": order_id,
            "status": status
        }
        
        body = json.dumps(message_data).encode("utf-8")
        
        await self.channel.default_exchange.publish(
            aio_pika.Message(
                body=body,
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT
            ),
            routing_key=settings.rabbitmq_queue
        )
        print(f"[RabbitMQ] Mensagem de criação de pedido enviada. ID: {order_id}")

    async def close(self) -> None:
        if self.connection:
            await self.connection.close()
            print("[RabbitMQ] Conexão encerrada.")

# Instância única do produtor RabbitMQ
rabbitmq_producer = RabbitMQProducer()
