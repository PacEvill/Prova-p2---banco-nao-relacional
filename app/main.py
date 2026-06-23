import uuid
from contextlib import asynccontextmanager
from typing import List

from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import db_manager
from app.rabbitmq_client import rabbitmq_producer
from app.kafka_client import kafka_producer
from app.schemas import PedidoCriar, PedidoExibicao

@asynccontextmanager
async def app_lifespan(app: FastAPI):
    """
    Gerencia o ciclo de vida da aplicação (Lifespan).
    Inicializa conexões com MongoDB, RabbitMQ e Kafka na inicialização,
    e garante o fechamento correto dos recursos no encerramento.
    """
    # Inicializa MongoDB
    db_manager.connect()
    
    # Inicializa RabbitMQ (silencia erro no startup para permitir resiliência no Docker)
    try:
        await rabbitmq_producer.connect()
    except Exception as err:
        print(f"[Aviso de Inicialização] RabbitMQ temporariamente inacessível: {err}")

    # Inicializa Kafka (silencia erro no startup para resiliência de boot)
    try:
        await kafka_producer.start()
    except Exception as err:
        print(f"[Aviso de Inicialização] Kafka temporariamente inacessível: {err}")

    yield

    # Encerra os clientes
    db_manager.close()
    try:
        await rabbitmq_producer.close()
    except Exception as err:
        print(f"Erro ao fechar conexão do RabbitMQ: {err}")
        
    try:
        await kafka_producer.stop()
    except Exception as err:
        print(f"Erro ao parar produtor Kafka: {err}")

# Definição do App FastAPI com título customizado
app = FastAPI(
    title="API de Gerenciamento de Pedidos (E-commerce NoSQL)",
    description="Interface para cadastro, listagem de pedidos com envio assíncrono para RabbitMQ e Kafka.",
    version="2.0.0",
    lifespan=app_lifespan
)

@app.get("/health", tags=["Monitoramento"])
async def health_check():
    """
    Endpoint simples para validação do status de saúde da aplicação.
    """
    return {
        "status": "ativo",
        "ambiente": "producao" if settings.mongo_uri != "mongodb://localhost:27017" else "desenvolvimento"
    }

@app.post(
    "/pedidos", 
    response_model=PedidoExibicao, 
    status_code=status.HTTP_201_CREATED,
    tags=["Pedidos"],
    summary="Cadastrar um novo pedido"
)
async def criar_pedido(dados: PedidoCriar):
    """
    Cadastra um novo pedido no MongoDB:
    1. Gera um identificador único baseado em UUID.
    2. Define o status como PENDENTE.
    3. Salva os dados no MongoDB.
    4. Publica a mensagem de criação na fila do RabbitMQ.
    5. Publica o evento no tópico do Kafka.
    """
    pedido_id = str(uuid.uuid4())
    
    documento_pedido = {
        "_id": pedido_id,
        "nome_cliente": dados.nome_cliente,
        "nome_produto": dados.nome_produto,
        "quantidade": dados.quantidade,
        "status": "PENDENTE"
    }

    # 1. Salvar no MongoDB
    try:
        await db_manager.collection.insert_one(documento_pedido)
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao salvar pedido no banco de dados: {str(err)}"
        )

    # 2. Publicar no RabbitMQ
    try:
        # Se não estiver conectado por atraso de boot, tenta reconectar
        if not rabbitmq_producer.channel:
            await rabbitmq_producer.connect()
        await rabbitmq_producer.publish_order_notification(pedido_id, "PENDENTE")
    except Exception as err:
        print(f"[Erro RabbitMQ] Falha ao enviar evento para o pedido {pedido_id}: {err}")
        # Em produção, poderíamos optar por armazenar numa tabela de dead-letter ou prosseguir.
        # Conforme o escopo escolar, vamos apenas logar para evitar travar a API se a fila falhar.

    # 3. Publicar no Kafka
    # Prepara payload formatado para o Kafka
    payload_kafka = {
        "id": pedido_id,
        "nome_cliente": dados.nome_cliente,
        "nome_produto": dados.nome_produto,
        "quantidade": dados.quantidade,
        "status": "PENDENTE",
        "tipo_evento": "PEDIDO_CRIADO"
    }
    try:
        if not kafka_producer.producer:
            await kafka_producer.start()
        await kafka_producer.publish_order_event(payload_kafka)
    except Exception as err:
        print(f"[Erro Kafka] Falha ao enviar evento para o pedido {pedido_id}: {err}")

    # Retorna o pedido criado
    return PedidoExibicao(
        id=pedido_id,
        nome_cliente=dados.nome_cliente,
        nome_produto=dados.nome_produto,
        quantidade=dados.quantidade,
        status="PENDENTE"
    )

@app.get(
    "/pedidos", 
    response_model=List[PedidoExibicao], 
    status_code=status.HTTP_200_OK,
    tags=["Pedidos"],
    summary="Listar todos os pedidos"
)
async def listar_pedidos():
    """
    Retorna a lista completa de pedidos armazenados no MongoDB.
    """
    try:
        cursor = db_manager.collection.find()
        resultados = []
        async for doc in cursor:
            resultados.append(
                PedidoExibicao(
                    id=doc["_id"],
                    nome_cliente=doc["nome_cliente"],
                    nome_produto=doc["nome_produto"],
                    quantidade=doc["quantidade"],
                    status=doc["status"]
                )
            )
        return resultados
    except Exception as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao buscar pedidos no banco de dados: {str(err)}"
        )
