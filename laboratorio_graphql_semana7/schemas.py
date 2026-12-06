import strawberry


@strawberry.input
class DepositoInput:
    cuenta_origen: str
    monto: float
    es_preferencial: bool


@strawberry.type
class DepositoResponse:
    id_transaccion: str
    nuevo_saldo: float
    estado: str
    mensaje: str