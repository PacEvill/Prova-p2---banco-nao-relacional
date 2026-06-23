def test_health_check(api_client):
    """
    Testa se o endpoint de health check está respondendo normalmente.
    """
    response = api_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ativo"

def test_criar_pedido_sucesso(api_client, mock_external_services):
    """
    Testa o cadastro de um pedido válido:
    - Verifica se retorna 201 Created.
    - Verifica se gera o ID e define status como PENDENTE.
    - Valida se o registro foi salvo no banco mockado.
    - Valida o disparo das mensagens assíncronas para RabbitMQ e Kafka.
    """
    payload = {
        "nome_cliente": "Diego Silva",
        "nome_produto": "Teclado Mecânico RGB",
        "quantidade": 2
    }
    
    response = api_client.post("/pedidos", json=payload)
    assert response.status_code == 201
    
    data = response.json()
    assert "id" in data
    assert data["nome_cliente"] == payload["nome_cliente"]
    assert data["nome_produto"] == payload["nome_produto"]
    assert data["quantidade"] == payload["quantidade"]
    assert data["status"] == "PENDENTE"

    # Verifica persistência no MongoDB fictício
    assert len(mock_external_services["db"]) == 1
    pedido_salvo = mock_external_services["db"][0]
    assert pedido_salvo["_id"] == data["id"]
    assert pedido_salvo["nome_cliente"] == payload["nome_cliente"]
    assert pedido_salvo["status"] == "PENDENTE"

    # Verifica chamada de publicação no RabbitMQ
    mock_external_services["rabbitmq"].publish_order_notification.assert_called_once_with(
        data["id"], "PENDENTE"
    )

    # Verifica chamada de publicação no Kafka
    mock_external_services["kafka"].publish_order_event.assert_called_once()
    args, kwargs = mock_external_services["kafka"].publish_order_event.call_args
    evento_kafka = args[0]
    assert evento_kafka["id"] == data["id"]
    assert evento_kafka["nome_cliente"] == payload["nome_cliente"]
    assert evento_kafka["tipo_evento"] == "PEDIDO_CRIADO"

def test_criar_pedido_dados_invalidos(api_client, mock_external_services):
    """
    Valida que a API rejeita pedidos com quantidade negativa/zero ou strings vazias.
    """
    payload_invalido = {
        "nome_cliente": "",  # Min length 2
        "nome_produto": "Mouse",
        "quantidade": 0      # gt 0
    }
    
    response = api_client.post("/pedidos", json=payload_invalido)
    assert response.status_code == 422  # Unprocessable Entity (Erro de validação do Pydantic)
    assert len(mock_external_services["db"]) == 0

def test_listar_pedidos(api_client, mock_external_services):
    """
    Testa o endpoint de listagem de pedidos.
    Insere registros fictícios diretamente no banco de dados mockado e
    verifica se o endpoint GET /pedidos retorna todos eles corretamente.
    """
    # Popula dados de mock
    mock_external_services["db"].extend([
        {
            "_id": "uuid-1",
            "nome_cliente": "Ana Souza",
            "nome_produto": "Monitor 4K",
            "quantidade": 1,
            "status": "PENDENTE"
        },
        {
            "_id": "uuid-2",
            "nome_cliente": "Bruno Rocha",
            "nome_produto": "Cadeira Gamer",
            "quantidade": 2,
            "status": "APROVADO"
        }
    ])

    response = api_client.get("/pedidos")
    assert response.status_code == 200
    
    pedidos = response.json()
    assert len(pedidos) == 2
    
    assert pedidos[0]["id"] == "uuid-1"
    assert pedidos[0]["nome_cliente"] == "Ana Souza"
    assert pedidos[0]["status"] == "PENDENTE"
    
    assert pedidos[1]["id"] == "uuid-2"
    assert pedidos[1]["nome_cliente"] == "Bruno Rocha"
    assert pedidos[1]["status"] == "APROVADO"
