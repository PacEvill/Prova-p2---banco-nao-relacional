from pydantic import BaseModel, Field

class PedidoCriar(BaseModel):
    """
    Schema para validação dos dados de entrada ao criar um novo pedido.
    """
    nome_cliente: str = Field(
        ..., 
        min_length=2, 
        max_length=100, 
        examples=["Diego Silva"],
        description="Nome completo do cliente que está realizando o pedido"
    )
    nome_produto: str = Field(
        ..., 
        min_length=1, 
        max_length=150, 
        examples=["Teclado Mecânico RGB"],
        description="Nome do produto que está sendo comprado"
    )
    quantidade: int = Field(
        ..., 
        gt=0, 
        examples=[2],
        description="Quantidade solicitada do produto (deve ser maior que zero)"
    )

class PedidoExibicao(BaseModel):
    """
    Schema para representação de saída dos dados do pedido.
    """
    id: str = Field(..., description="Identificador único gerado para o pedido")
    nome_cliente: str = Field(..., description="Nome do cliente")
    nome_produto: str = Field(..., description="Nome do produto")
    quantidade: int = Field(..., description="Quantidade do produto")
    status: str = Field(..., description="Status do pedido (Padrão: PENDENTE)")
