import os
import uuid
from concurrent import futures
from datetime import datetime, date

import grpc

import banco_pb2
import banco_pb2_grpc


class BancoCentralServicer(banco_pb2_grpc.BancoCentralServiceServicer):

    def __init__(self):
        self.contador_turnos = 100
        os.makedirs("auditoria_fotos", exist_ok=True)

    # Operación 1
    def VerificarConectividad(self, request, context):
        ahora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        msg = f"Conexión exitosa desde Sede Central para Sucursal [{request.codigo_sucursal}] - Hora: {ahora}"
        return banco_pb2.ConectividadResponse(mensaje_bienvenida=msg)

    # Operación 2
    def ConsultarTipoCambio(self, request, context):
        tasas = {"USD": 3.75, "EUR": 4.08, "BRL": 0.68}
        valor = tasas.get(request.codigo_moneda.upper(), 1.00)
        return banco_pb2.TipoCambioResponse(valor_cambio=valor)

    # Operación 3
    def GenerarTicketTurno(self, request, context):
        self.contador_turnos += 1
        print(f"[Ventanilla {request.id_ventanilla}] Ticket asignado: {self.contador_turnos}")
        return banco_pb2.TicketResponse(numero_turno=self.contador_turnos)

    # Operación 4
    def ValidarFechaVencimiento(self, request, context):
        try:
            fecha_doc = date.fromisoformat(request.fecha_iso)
            vigente = fecha_doc >= date.today()
        except ValueError:
            vigente = False
        return banco_pb2.FechaResponse(es_vigente=vigente)

    # Operación 5
    def ResumirTransacciones(self, request, context):
        resultados = []
        for idx, codigo in enumerate(request.codigos_tx):
            estado = "PROCESADO" if idx % 2 == 0 else "RECHAZADO_FONDOS"
            resultados.append(f"{codigo}: {estado}")
        return banco_pb2.TransaccionesResponse(estados_tx=resultados)

    # Operación 6
    def ProcesarDepositoComplejo(self, request, context):
        saldo_base = 1500.00
        bono = 15.00 if request.es_preferencial else 0.00

        if request.monto <= 0:
            return banco_pb2.DepositoResponse(
                id_transaccion="N/A",
                nuevo_saldo=saldo_base,
                estado="ERROR",
                mensaje="El monto debe ser mayor a cero."
            )

        nuevo_saldo = saldo_base + request.monto + bono
        return banco_pb2.DepositoResponse(
            id_transaccion=f"TX-{uuid.uuid4().hex[:8].upper()}",
            nuevo_saldo=nuevo_saldo,
            estado="APROBADO",
            mensaje=f"Depósito en cuenta {request.cuenta_origen} aplicado (Bono pref: S/ {bono:.2f})."
        )

    # Operación 7 (bytes puros, sin Base64)
    def EnviarFotoCliente(self, request, context):
        nombre = os.path.basename(request.nombre_archivo)
        ruta = os.path.join("auditoria_fotos", f"{request.dni}_{nombre}")
        with open(ruta, "wb") as f:
            f.write(request.imagen_binaria)
        peso = len(request.imagen_binaria)
        return banco_pb2.FotoResponse(
            confirmacion="Imagen biométrica almacenada correctamente",
            tamano_bytes=peso,
            ruta_guardado=ruta
        )

    # Operación 8 (envío binario de PDF)
    def EmitirEstadoCuenta(self, request, context):
        archivo_origen = "plantilla_estado.pdf"
        if os.path.exists(archivo_origen):
            with open(archivo_origen, "rb") as f:
                contenido_pdf = f.read()
        else:
            contenido_pdf = b"%PDF-1.4 Documento simulado del Banco Financiero del Centro"

        periodo = request.periodo.replace("/", "-")
        nombre_salida = f"Estado_{request.numero_cuenta}_{periodo}.pdf"
        return banco_pb2.EstadoCuentaResponse(
            nombre_pdf=nombre_salida,
            archivo_pdf=contenido_pdf
        )


def iniciar_servidor():
    # Binding en 0.0.0.0:50051 para aceptar conexiones de toda la red LAN
    # Se amplía el límite de 4 MB que trae gRPC para recibir fotos más pesadas
    opciones = [
        ("grpc.max_receive_message_length", 20 * 1024 * 1024),
        ("grpc.max_send_message_length", 20 * 1024 * 1024),
    ]
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10), options=opciones)
    banco_pb2_grpc.add_BancoCentralServiceServicer_to_server(BancoCentralServicer(), server)
    server.add_insecure_port("0.0.0.0:50051")
    server.start()
    print("=== SERVIDOR gRPC SEDE CENTRAL ACTIVO EN 0.0.0.0:50051 ===")
    server.wait_for_termination()


if __name__ == "__main__":
    iniciar_servidor()