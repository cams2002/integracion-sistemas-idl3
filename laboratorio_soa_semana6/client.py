import base64
import os
from datetime import date

from zeep import Client
from zeep.exceptions import Fault

NS = "{banco.central.soap}"
CARPETA_DESCARGAS = "descargas"


def conectar():
    ip = input("IP del servidor (Enter = 127.0.0.1): ").strip() or "127.0.0.1"
    wsdl_url = f"http://{ip}:8000/?wsdl"
    print(f"Conectando a {wsdl_url} ...")
    client = Client(wsdl_url)
    print("Contrato WSDL cargado correctamente.\n")
    return client


def op1_conectividad(client):
    sucursal = input("Nombre o código de la sucursal: ")
    print(client.service.verificar_conectividad(sucursal))


def op2_tipo_cambio(client):
    moneda = input("Código de moneda (USD / EUR): ")
    valor = client.service.consultar_tipo_cambio(moneda)
    print(f"Tipo de cambio {moneda.upper()}: S/ {valor}")


def op3_ticket_turno(client):
    ventanilla = int(input("ID de ventanilla (número): "))
    turno = client.service.generar_ticket_turno(ventanilla)
    print(f"Ventanilla {ventanilla} -> turno asignado N.° {turno}")


def op4_fecha_vencimiento(client):
    texto = input("Fecha de vencimiento (YYYY-MM-DD): ")
    vigente = client.service.validar_fecha_vencimiento(date.fromisoformat(texto))
    print("VIGENTE" if vigente else "VENCIDA")


def op5_transacciones(client):
    texto = input("Códigos de transacción separados por coma (ej. TX001,TX002,AB12): ")
    codigos = [c.strip() for c in texto.split(",") if c.strip()]
    # Spyne publica Array(Unicode) como el tipo complejo stringArray
    arreglo_type = client.get_type(f"{NS}stringArray")
    estados = client.service.resumir_transacciones(arreglo_type(string=codigos))
    for estado in estados or []:
        print(" -", estado)


def op6_deposito(client):
    deposito_type = client.get_type(f"{NS}DepositoInput")
    deposito = deposito_type(
        cuenta_origen=input("Cuenta origen (ej. 001-1234567): "),
        monto=float(input("Monto a depositar: ")),
        es_preferencial=input("¿Cuenta preferencial? (s/n): ").strip().lower() == "s"
    )
    r = client.service.procesar_deposito(deposito)
    print(f"ID transacción : {r.id_transaccion}")
    print(f"Nuevo saldo    : S/ {r.nuevo_saldo:,.2f}")
    print(f"Estado         : {r.estado}")
    print(f"Mensaje        : {r.mensaje}")


def op7_foto_cliente(client):
    dni = input("DNI del cliente: ")
    ruta = input("Ruta de la imagen (JPG o PNG): ").strip().strip('"')
    with open(ruta, "rb") as archivo:
        imagen_base64 = base64.b64encode(archivo.read()).decode("utf-8")
    print(f"Enviando imagen ({len(imagen_base64)} caracteres en Base64)...")
    print(client.service.enviar_foto_cliente(dni, imagen_base64))


def op8_estado_cuenta(client):
    cuenta = input("Número de cuenta (ej. 001-1234567): ")
    periodo = input("Mes/año (ej. 11/2026): ")
    pdf_base64 = client.service.emitir_estado_cuenta(cuenta, periodo)

    os.makedirs(CARPETA_DESCARGAS, exist_ok=True)
    ruta = os.path.join(CARPETA_DESCARGAS, f"estado_cuenta_{cuenta}_{periodo.replace('/', '-')}.pdf")
    with open(ruta, "wb") as archivo:
        archivo.write(base64.b64decode(pdf_base64))
    print(f"PDF recibido y guardado en: {os.path.abspath(ruta)}")


OPCIONES = {
    "1": ("Verificar conectividad", op1_conectividad),
    "2": ("Consultar tipo de cambio", op2_tipo_cambio),
    "3": ("Generar ticket de turno", op3_ticket_turno),
    "4": ("Validar fecha de vencimiento", op4_fecha_vencimiento),
    "5": ("Resumen de transacciones", op5_transacciones),
    "6": ("Procesar depósito", op6_deposito),
    "7": ("Enviar foto del cliente", op7_foto_cliente),
    "8": ("Emitir estado de cuenta (PDF)", op8_estado_cuenta),
}


def menu():
    client = conectar()
    while True:
        print("\n===== SUCURSAL - CLIENTE SOAP =====")
        for numero, (nombre, _) in OPCIONES.items():
            print(f"{numero}. {nombre}")
        print("0. Salir")
        opcion = input("Seleccione una operación: ").strip()

        if opcion == "0":
            print("Hasta luego.")
            break
        if opcion not in OPCIONES:
            print("Opción inválida.")
            continue

        print(f"\n--- Operación {opcion}: {OPCIONES[opcion][0]} ---")
        try:
            OPCIONES[opcion][1](client)
        except Fault as e:
            print(f"El servidor rechazó la petición: {e.message}")
        except (ValueError, FileNotFoundError) as e:
            print(f"Dato inválido: {e}")


if __name__ == "__main__":
    menu()