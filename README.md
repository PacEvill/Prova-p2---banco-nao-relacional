# Sistema de Gerenciamento de Pedidos - API Assíncrona

Este projeto foi desenvolvido como parte da Avaliação P2 da disciplina de Banco de Dados Não Relacionais. Trata-se de uma API de gerenciamento de pedidos construída em **FastAPI**, com persistência no **MongoDB** e integração assíncrona orientada a eventos utilizando **RabbitMQ** (fila) e **Apache Kafka** (tópico).

---

## 🛠️ Tecnologias Utilizadas

- **FastAPI**: Framework Python moderno de alta performance para APIs.
- **MongoDB**: Banco de dados não relacional orientado a documentos para persistência dos pedidos.
- **RabbitMQ**: Message broker utilizado para enfileirar notificações mínimas de criação de pedidos.
- **Apache Kafka** & **Zookeeper**: Plataforma de streaming utilizada para publicar eventos detalhados de pedidos criados.
- **Pytest**: Framework para testes automatizados unitários e de integração.
- **Docker & Docker Compose**: Ferramentas para conteinerização e orquestração dos serviços.

---

## 📂 Estrutura do Projeto

A arquitetura do projeto foi estruturada visando a separação de responsabilidades e facilidade de testes:

```text
Prova p2/
├── app/
│   ├── __init__.py
│   ├── config.py             # Configurações centralizadas via Pydantic Settings
│   ├── database.py           # Gerenciamento da conexão com o MongoDB (Motor)
│   ├── kafka_client.py       # Wrapper de conexão e publicação no Kafka (aiokafka)
│   ├── main.py               # Definição dos endpoints e ciclo de vida (Lifespan)
│   ├── rabbitmq_client.py    # Wrapper de conexão e publicação no RabbitMQ (aio-pika)
│   └── schemas.py            # Modelos de validação de dados (Pydantic v2)
├── tests/
│   ├── __init__.py
│   ├── conftest.py           # Configuração de fixtures e mocks automáticos
│   └── test_api.py           # Testes automatizados (criação e listagem de pedidos)
├── Dockerfile                # Configuração de build da imagem da API FastAPI
├── docker-compose.yml        # Orquestração de todos os serviços da arquitetura
├── requirements.txt          # Dependências do projeto
├── .gitignore                # Arquivos ignorados pelo Git
└── README.md                 # Instruções de execução e documentação
```

---

## 🚀 Como Executar o Projeto

Todos os serviços da arquitetura (FastAPI, MongoDB, RabbitMQ, Kafka, Zookeeper) estão configurados para iniciar com um **único comando** através do Docker Compose.

### Passo 1: Iniciar os Contêineres
Na raiz do projeto (onde está o arquivo `docker-compose.yml`), execute o comando abaixo:

```bash
docker-compose up --build
```

Este comando irá baixar as imagens oficiais, construir a imagem da API e subir todos os serviços na mesma rede virtualizada (`app-network`).

### Passo 2: Acessar a Documentação Interativa da API
Assim que os contêineres estiverem em execução, a API estará disponível em `http://localhost:8000`. Você pode interagir com os endpoints utilizando as documentações automáticas geradas pelo FastAPI:
- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Redoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🧪 Como Executar os Testes Automatizados

Os testes automatizados foram criados utilizando `pytest`. Eles usam fixtures que interceptam chamadas externas (MongoDB, RabbitMQ e Kafka) por meio de mocks em memória. Com isso, os testes podem ser executados instantaneamente de forma isolada do ambiente real de banco/mensageria.

### Execução via Ambiente Virtual Local
Ative o ambiente virtual configurado no projeto e rode o comando `pytest`:

```bash
# Ativar o ambiente virtual de referência
source "/home/diego_silva/Documentos/FACULDADE/5° Periodo/01. Banco de Dados Não Relacionais/aula 7/.venv/bin/activate"

# Executar os testes a partir da pasta raiz da Prova p2
PYTHONPATH=. pytest -v
```

---

## 🔌 Documentação dos Endpoints

### 1. Criar um Pedido
- **Rota:** `POST /pedidos`
- **Descrição:** Cadastra um novo pedido no MongoDB, publica uma notificação simplificada no RabbitMQ e um evento detalhado no Kafka. O status inicial é definido como `PENDENTE`.
- **Corpo da Requisição (JSON):**
  ```json
  {
    "nome_cliente": "Diego Silva",
    "nome_produto": "Teclado Mecânico RGB",
    "quantidade": 2
  }
  ```
- **Resposta de Sucesso (201 Created):**
  ```json
  {
    "id": "c1388047-9759-40e1-b3b4-e223bf029517",
    "nome_cliente": "Diego Silva",
    "nome_produto": "Teclado Mecânico RGB",
    "quantidade": 2,
    "status": "PENDENTE"
  }
  ```

### 2. Listar Pedidos
- **Rota:** `GET /pedidos`
- **Descrição:** Retorna uma lista de todos os pedidos salvos no banco MongoDB.
- **Resposta de Sucesso (200 OK):**
  ```json
  [
    {
      "id": "c1388047-9759-40e1-b3b4-e223bf029517",
      "nome_cliente": "Diego Silva",
      "nome_produto": "Teclado Mecânico RGB",
      "quantidade": 2,
      "status": "PENDENTE"
    }
  ]
  ```

### 3. Validação de Saúde (Health Check)
- **Rota:** `GET /health`
- **Descrição:** Verifica se a API está respondendo.
- **Resposta de Sucesso (200 OK):**
  ```json
  {
    "status": "ativo",
    "ambiente": "desenvolvimento"
  }
  ```

---

## 📬 Mensagens e Eventos Publicados

- **RabbitMQ**: Publica uma mensagem na fila `fila_pedidos_criados` com o payload mínimo identificador:
  ```json
  {
    "id": "c1388047-9759-40e1-b3b4-e223bf029517",
    "status": "PENDENTE"
  }
  ```
- **Kafka**: Publica um evento completo no tópico `topic_pedidos_eventos` para processamento distribuído:
  ```json
  {
    "id": "c1388047-9759-40e1-b3b4-e223bf029517",
    "nome_cliente": "Diego Silva",
    "nome_produto": "Teclado Mecânico RGB",
    "quantidade": 2,
    "status": "PENDENTE",
    "tipo_evento": "PEDIDO_CRIADO"
  }
  ```
