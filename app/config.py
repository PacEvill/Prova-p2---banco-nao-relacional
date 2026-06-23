import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class AppConfig(BaseSettings):
    """
    Configuração centralizada da aplicação gerenciada pelo Pydantic Settings.
    Lê variáveis de ambiente ou utiliza os padrões definidos.
    """
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Configurações do MongoDB
    mongo_uri: str = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    mongo_db_name: str = os.getenv("MONGO_DB_NAME", "ecommerce_db")
    mongo_collection: str = "pedidos_registro"

    # Configurações do RabbitMQ
    rabbitmq_url: str = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")
    rabbitmq_queue: str = os.getenv("RABBITMQ_QUEUE", "fila_pedidos_criados")

    # Configurações do Kafka
    kafka_bootstrap_servers: str = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    kafka_topic: str = os.getenv("KAFKA_TOPIC", "topic_pedidos_eventos")

# Instanciação global das configurações
settings = AppConfig()
