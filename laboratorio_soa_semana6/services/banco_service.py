import base64
import binascii
import os
import re
import uuid
from datetime import date, datetime

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from spyne import ServiceBase, srpc, Unicode, Float, Integer, Boolean, Date, Array, Fault

from models.banco_models import DepositoInput, DepositoOutput

# Carpetas de trabajo de la Sede Central
CARPETA_FOTOS = "auditoria_fotos"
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


class BancoCentralService(ServiceBase):

    # Operación 1: Texto -> Texto
    @srpc(Unicode, _returns=Unicode)
    def verificar_conectividad(sucursal):
        hora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"Conexión establecida con la Sede Central. Bienvenida sucursal {sucursal}. Hora del servidor: {hora}"

    # Operación 2: Texto -> Decimal
    @srpc(Unicode, _returns=Float)
    def consultar_tipo_cambio(moneda):
        codigo = moneda.strip().upper()
        if codigo not in TIPOS_DE_CAMBIO:
            raise Fault(faultcode="Client.MonedaNoSoportada",
                        faultstring=f"La moneda {codigo} no está soportada. Use USD o EUR.")
        return TIPOS_DE_CAMBIO[codigo]

    # Operación 3: Entero -> Entero
    @srpc(Integer, _returns=Integer)
    def generar_ticket_turno(id_ventanilla):
        TURNOS_POR_VENTANILLA[id_ventanilla] = TURNOS_POR_VENTANILLA.get(id_ventanilla, 0) + 1
        return TURNOS_POR_VENTANILLA[id_ventanilla]

    # Operación 4: Fecha -> Booleano
    @srpc(Date, _returns=Boolean)
    def validar_fecha_vencimiento(fecha_vencimiento):
        return fecha_vencimiento >= date.today()

    # Operación 5: Array de textos -> Array de textos
    @srpc(Array(Unicode), _returns=Array(Unicode))
    def resumir_transacciones(codigos):
        resultado = []
        procesados = set()
        for codigo in codigos or []:
            codigo = codigo.strip().upper()
            if not re.fullmatch(r"TX\d{3,}", codigo):
                resultado.append(f"{codigo}: RECHAZADO (formato inválido)")
            elif codigo in procesados:
                resultado.append(f"{codigo}: RECHAZADO (código duplicado)")
            else:
                procesados.add(codigo)
                resultado.append(f"{codigo}: PROCESADO")
        return resultado

    # Operación 6: DTO -> DTO
    @srpc(DepositoInput, _returns=DepositoOutput)
    def procesar_deposito(deposito):
        id_tx = f"DEP-{uuid.uuid4().hex[:8].upper()}"
        cuenta = deposito.cuenta_origen

        if cuenta not in SALDOS:
            return DepositoOutput(id_transaccion=id_tx, nuevo_saldo=0.0, estado="RECHAZADO",
                                  mensaje=f"La cuenta {cuenta} no existe en la Sede Central.")

        if deposito.monto <= 0:
            return DepositoOutput(id_transaccion=id_tx, nuevo_saldo=SALDOS[cuenta], estado="RECHAZADO",
                                  mensaje="El monto a depositar debe ser mayor a cero.")

        limite = LIMITE_DEPOSITO_PREFERENCIAL if deposito.es_preferencial else LIMITE_DEPOSITO_NORMAL
        if deposito.monto > limite:
            return DepositoOutput(id_transaccion=id_tx, nuevo_saldo=SALDOS[cuenta], estado="OBSERVADO",
                                  mensaje=f"El monto supera el límite de S/ {limite:,.2f} por depósito y requiere validar el origen de los fondos.")

        SALDOS[cuenta] = round(SALDOS[cuenta] + deposito.monto, 2)
        tipo = "preferencial" if deposito.es_preferencial else "regular"
        return DepositoOutput(id_transaccion=id_tx, nuevo_saldo=SALDOS[cuenta], estado="APROBADO",
                              mensaje=f"Depósito de S/ {deposito.monto:,.2f} registrado en la cuenta {tipo} {cuenta}.")

    # Operación 7: Imagen Base64 -> Texto
    @srpc(Unicode, Unicode, _returns=Unicode)
    def enviar_foto_cliente(dni, imagen_base64):
        try:
            contenido = base64.b64decode(imagen_base64, validate=True)
        except (binascii.Error, ValueError):
            raise Fault(faultcode="Client.Base64Invalido",
                        faultstring="La imagen no es una cadena Base64 válida.")

        if contenido.startswith(b"\x89PNG"):
            extension = "png"
        elif contenido.startswith(b"\xff\xd8"):
            extension = "jpg"
        else:
            raise Fault(faultcode="Client.FormatoNoSoportado",
                        faultstring="Solo se aceptan imágenes JPEG o PNG.")

        os.makedirs(CARPETA_FOTOS, exist_ok=True)
        nombre = f"{dni}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{extension}"
        ruta = os.path.join(CARPETA_FOTOS, nombre)
        with open(ruta, "wb") as archivo:
            archivo.write(contenido)

        peso_kb = len(contenido) / 1024
        return f"Foto del DNI {dni} recibida correctamente. Peso: {peso_kb:.2f} KB. Ruta de almacenamiento: {ruta}"

    # Operación 8: Texto -> PDF Base64
    @srpc(Unicode, Unicode, _returns=Unicode)
    def emitir_estado_cuenta(numero_cuenta, periodo):
        os.makedirs(CARPETA_DOCUMENTOS, exist_ok=True)
        periodo_archivo = periodo.replace("/", "-")
        ruta_pdf = os.path.join(CARPETA_DOCUMENTOS, f"estado_cuenta_{numero_cuenta}_{periodo_archivo}.pdf")

        # La Central genera el reporte y lo guarda en disco
        pdf = canvas.Canvas(ruta_pdf, pagesize=A4)
        pdf.setFont("Helvetica-Bold", 16)
        pdf.drawString(72, 780, "Banco Financiero del Centro - Sede Central")
        pdf.setFont("Helvetica", 12)
        pdf.drawString(72, 750, "ESTADO DE CUENTA")
        pdf.drawString(72, 720, f"Número de cuenta: {numero_cuenta}")
        pdf.drawString(72, 700, f"Periodo: {periodo}")
        pdf.drawString(72, 680, f"Saldo disponible: S/ {SALDOS.get(numero_cuenta, 0.0):,.2f}")
        pdf.drawString(72, 650, f"Emitido el {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} vía servicio SOAP.")
        pdf.save()

        # Luego lo lee desde el disco y lo devuelve en Base64
        with open(ruta_pdf, "rb") as archivo:
            return base64.b64encode(archivo.read()).decode("utf-8")