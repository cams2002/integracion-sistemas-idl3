import base64
import binascii
import os
import re
import uuid
from datetime import date, datetime
from typing import List

import strawberry
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from schemas import DepositoInput, DepositoResponse

# Carpetas de trabajo de la Sede Central
CARPETA_AUDITORIA = "auditoria"
CARPETA_DOCUMENTOS = "documentos"

# Datos simulados en memoria
TIPOS_DE_CAMBIO = {"USD": 3.38, "EUR": 3.95}
TURNOS_POR_VENTANILLA = {}
SALDOS = {
    "001-1234567": 1500.00,
    "001-7654321": 25000.00,
}
LIMITE_DEPOSITO_NORMAL = 10000.00
LIMITE_DEPOSITO_PREFERENCIAL = 100000.00


@strawberry.type
class Query:

    # Operación 1: verificarConectividad
    @strawberry.field
    def verificar_conectividad(self, sucursal: str) -> str:
        hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"Conexión establecida con la Sede Central. Bienvenida sucursal {sucursal}. Hora del servidor: {hora}"

    # Operación 2: consultarTipoCambio
    @strawberry.field
    def consultar_tipo_cambio(self, moneda: str) -> float:
        codigo = moneda.strip().upper()
        if codigo not in TIPOS_DE_CAMBIO:
            raise ValueError(f"La moneda {codigo} no está soportada. Use USD o EUR.")
        return TIPOS_DE_CAMBIO[codigo]

    # Operación 4: validarVencimiento
    @strawberry.field
    def validar_vencimiento(self, fecha_vencimiento: str) -> bool:
        try:
            fecha = date.fromisoformat(fecha_vencimiento)
        except ValueError:
            raise ValueError("La fecha debe tener el formato YYYY-MM-DD.")
        return fecha >= date.today()

    # Operación 5: resumenTransacciones
    @strawberry.field
    def resumen_transacciones(self, codigos: List[str]) -> List[str]:
        resultado = []
        procesados = set()
        for codigo in codigos:
            codigo = codigo.strip().upper()
            if not re.fullmatch(r"TX\d{3,}", codigo):
                resultado.append(f"{codigo}: RECHAZADO (formato inválido)")
            elif codigo in procesados:
                resultado.append(f"{codigo}: RECHAZADO (código duplicado)")
            else:
                procesados.add(codigo)
                resultado.append(f"{codigo}: PROCESADO")
        return resultado

    # Operación 8: emitirEstadoCuenta
    @strawberry.field
    def emitir_estado_cuenta(self, numero_cuenta: str, periodo: str) -> str:
        os.makedirs(CARPETA_DOCUMENTOS, exist_ok=True)
        ruta_pdf = os.path.join(CARPETA_DOCUMENTOS, f"estado_cuenta_{numero_cuenta}_{periodo.replace('/', '-')}.pdf")

        # La Central genera el reporte y lo guarda en disco
        pdf = canvas.Canvas(ruta_pdf, pagesize=A4)
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(72, 780, "Banco Financiero del Centro - Sede Central")
        pdf.setFont("Helvetica", 12)
        pdf.drawString(72, 750, "ESTADO DE CUENTA")
        pdf.drawString(72, 720, f"Número de cuenta: {numero_cuenta}")
        pdf.drawString(72, 700, f"Periodo: {periodo}")
        pdf.drawString(72, 680, f"Saldo disponible: S/ {SALDOS.get(numero_cuenta, 0.0):,.2f}")
        pdf.drawString(72, 650, f"Emitido el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} vía API GraphQL.")
        pdf.save()

        # Luego lo lee desde el disco en modo binario y lo devuelve en Base64
        with open(ruta_pdf, "rb") as archivo:
            return base64.b64encode(archivo.read()).decode("utf-8")


@strawberry.type
class Mutation:

    # Operación 3: generarTicketTurno
    @strawberry.mutation
    def generar_ticket_turno(self, id_ventanilla: int) -> int:
        TURNOS_POR_VENTANILLA[id_ventanilla] = TURNOS_POR_VENTANILLA.get(id_ventanilla, 0) + 1
        return TURNOS_POR_VENTANILLA[id_ventanilla]

    # Operación 6: procesarDeposito
    @strawberry.mutation
    def procesar_deposito(self, datos: DepositoInput) -> DepositoResponse:
        id_tx = f"DEP-{uuid.uuid4().hex[:8].upper()}"
        cuenta = datos.cuenta_origen

        if cuenta not in SALDOS:
            return DepositoResponse(id_transaccion=id_tx, nuevo_saldo=0.0, estado="RECHAZADO",
                                    mensaje=f"La cuenta {cuenta} no existe en la Sede Central.")

        if datos.monto <= 0:
            return DepositoResponse(id_transaccion=id_tx, nuevo_saldo=SALDOS[cuenta], estado="RECHAZADO",
                                    mensaje="El monto a depositar debe ser mayor a cero.")

        limite = LIMITE_DEPOSITO_PREFERENCIAL if datos.es_preferencial else LIMITE_DEPOSITO_NORMAL
        if datos.monto > limite:
            return DepositoResponse(id_transaccion=id_tx, nuevo_saldo=SALDOS[cuenta], estado="OBSERVADO",
                                    mensaje=f"El monto supera el límite de S/ {limite:,.2f} por depósito y requiere validar el origen de los fondos.")

        SALDOS[cuenta] = round(SALDOS[cuenta] + datos.monto, 2)
        tipo = "preferencial" if datos.es_preferencial else "regular"
        return DepositoResponse(id_transaccion=id_tx, nuevo_saldo=SALDOS[cuenta], estado="APROBADO",
                                mensaje=f"Depósito de S/ {datos.monto:,.2f} registrado en la cuenta {tipo} {cuenta}.")

    # Operación 7: subirFotoCliente
    @strawberry.mutation
    def subir_foto_cliente(self, dni: str, imagen_base64: str) -> str:
        try:
            contenido = base64.b64decode(imagen_base64, validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("La imagen no es una cadena Base64 válida.")

        if contenido.startswith(b"\x89PNG"):
            extension = "png"
        elif contenido.startswith(b"\xff\xd8"):
            extension = "jpg"
        else:
            raise ValueError("Solo se aceptan imágenes JPEG o PNG.")

        os.makedirs(CARPETA_AUDITORIA, exist_ok=True)
        ruta = os.path.join(CARPETA_AUDITORIA, f"{dni}.{extension}")
        with open(ruta, "wb") as archivo:
            archivo.write(contenido)

        return f"Foto del DNI {dni} recibida correctamente. Peso: {len(contenido)} bytes. Ruta de almacenamiento: {ruta}"