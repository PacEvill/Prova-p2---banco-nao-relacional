from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

class MongoDBManager:
    """
    Gerenciador da conexão assíncrona com o MongoDB.
    """
    def __init__(self):
        self.client = None
        self.db = None

    def connect(self) -> None:
        self.client = AsyncIOMotorClient(settings.mongo_uri)
        self.db = self.client[settings.mongo_db_name]
        print(f"[MongoDB] Conectado com sucesso em: {settings.mongo_uri.split('@')[-1]}")

    def close(self) -> None:
        if self.client:
            self.client.close()
            print("[MongoDB] Conexão encerrada.")

    @property
    def collection(self):
        if self.db is None:
            raise RuntimeError("Database connection has not been established.")
        return self.db[settings.mongo_collection]

# Instância única do gerenciador de banco de dados
db_manager = MongoDBManager()
