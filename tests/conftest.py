import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

@pytest.fixture(autouse=True)
def mock_external_services(monkeypatch):
    """
    Fixture automática que intercepta conexões com MongoDB, RabbitMQ e Kafka,
    substituindo-as por mocks em memória. Permite testar a API de forma
    isolada e rápida sem necessitar de infraestrutura rodando localmente.
    """
    # Banco de dados simulado em memória
    simulated_db = []

    class MockAsyncCursor:
        def __init__(self, data):
            self.data = data
            self.idx = 0

        def __aiter__(self):
            return self

        async def __anext__(self):
            if self.idx < len(self.data):
                item = self.data[self.idx]
                self.idx += 1
                return item
            raise StopAsyncIteration

    # Mock para a coleção do MongoDB
    mock_collection = MagicMock()
    
    async def mock_insert_one(document):
        simulated_db.append(document)
        # Mock do resultado da inserção
        result = MagicMock()
        result.inserted_id = document["_id"]
        return result

    def mock_find():
        return MockAsyncCursor(simulated_db)

    mock_collection.insert_one = mock_insert_one
    mock_collection.find = mock_find

    # Aplica patches no db_manager
    from app.database import MongoDBManager
    monkeypatch.setattr("app.database.db_manager.connect", MagicMock())
    monkeypatch.setattr("app.database.db_manager.close", MagicMock())
    monkeypatch.setattr(MongoDBManager, "collection", property(lambda self: mock_collection))

    # Mock RabbitMQ
    mock_rmq = AsyncMock()
    mock_rmq.channel = MagicMock() # Simula canal ativo
    monkeypatch.setattr("app.rabbitmq_client.rabbitmq_producer.connect", mock_rmq.connect)
    monkeypatch.setattr("app.rabbitmq_client.rabbitmq_producer.publish_order_notification", mock_rmq.publish_order_notification)
    monkeypatch.setattr("app.rabbitmq_client.rabbitmq_producer.close", mock_rmq.close)
    # Define a propriedade channel no mock
    monkeypatch.setattr("app.rabbitmq_client.rabbitmq_producer.channel", mock_rmq.channel)

    # Mock Kafka
    mock_kafka = MagicMock()
    mock_kafka.start = AsyncMock()
    mock_kafka.publish_order_event = AsyncMock()
    mock_kafka.stop = AsyncMock()
    mock_kafka.producer = MagicMock() # Simula produtor ativo
    monkeypatch.setattr("app.kafka_client.kafka_producer.start", mock_kafka.start)
    monkeypatch.setattr("app.kafka_client.kafka_producer.publish_order_event", mock_kafka.publish_order_event)
    monkeypatch.setattr("app.kafka_client.kafka_producer.stop", mock_kafka.stop)
    monkeypatch.setattr("app.kafka_client.kafka_producer.producer", mock_kafka.producer)

    return {
        "db": simulated_db,
        "rabbitmq": mock_rmq,
        "kafka": mock_kafka
    }

@pytest.fixture
def api_client():
    """
    Fixture que fornece um cliente de teste HTTP configurado com o FastAPI.
    """
    from app.main import app
    with TestClient(app) as client:
        yield client
