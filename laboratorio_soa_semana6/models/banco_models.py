from spyne import ComplexModel, Unicode, Float, Boolean


class DepositoInput(ComplexModel):
    __namespace__ = "banco.central.soap"

    cuenta_origen = Unicode(min_len=1, nullable=False)
    monto = Float(nullable=False)
    es_preferencial = Boolean(nullable=False)


class DepositoOutput(ComplexModel):
    __namespace__ = "banco.central.soap"

    id_transaccion = Unicode
    nuevo_saldo = Float
    estado = Unicode
    mensaje = Unicode