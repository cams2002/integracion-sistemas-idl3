import base64
import json

import requests

URL = ""


def ejecutar_graphql(query: str, variables: dict = None):
    respuesta = requests.post(URL, json={"query": query, "variables": variables}, timeout=30)
    contenido = respuesta.json()
    if "errors" in contenido:
        raise RuntimeError(contenido["errors"][0]["message"])
    return contenido["data"]


def op1_conectividad():
    query = """
    query ($sucursal: String!) {
      verificarConectividad(sucursal: $sucursal)
    }"""
    data = ejecutar_graphql(query, {"sucursal": input("Nombre o código de la sucursal: ")})
    print(data["verificarConectividad"])


def op2_tipo_cambio():
    query = """
    query ($moneda: String!) {
      consultarTipoCambio(moneda: $moneda)
    }"""
    moneda = input("Código de moneda (USD / EUR): ")
    data = ejecutar_graphql(query, {"moneda": moneda})
    print(f"Tipo de cambio {moneda.upper()}: S/ {data['consultarTipoCambio']}")


def op3_ticket_turno():
    mutation = """
    mutation ($idVentanilla: Int!) {
      generarTicketTurno(idVentanilla: $idVentanilla)
    }"""
    ventanilla = int(input("ID de ventanilla (número): "))
    data = ejecutar_graphql(mutation, {"idVentanilla": ventanilla})
    print(f"Ventanilla {ventanilla} -> turno asignado N.° {data['generarTicketTurno']}")


def op4_vencimiento():
    query = """
    query ($fechaVencimiento: String!) {
      validarVencimiento(fechaVencimiento: $fechaVencimiento)
    }"""
    data = ejecutar_graphql(query, {"fechaVencimiento": input("Fecha de vencimiento (YYYY-MM-DD): ")})
    print("VIGENTE" if data["validarVencimiento"] else "VENCIDA")


def op5_transacciones():
    query = """
    query ($codigos: [String!]!) {
      resumenTransacciones(codigos: $codigos)
    }"""
    texto = input("Códigos de transacción separados por coma (ej. TX001,TX002,AB12): ")
    codigos = [c.strip() for c in texto.split(",") if c.strip()]
    data = ejecutar_graphql(query, {"codigos": codigos})
    for estado in data["resumenTransacciones"]:
        print(" -", estado)


def op6_deposito():
    mutation = """
    mutation ($datos: DepositoInput!) {
      procesarDeposito(datos: $datos) {
        idTransaccion
        nuevoSaldo
        estado
        mensaje
      }
    }"""
    datos = {
        "cuentaOrigen": input("Cuenta origen (ej. 001-1234567): "),
        "monto": float(input("Monto a depositar: ")),
        "esPreferencial": input("¿Cuenta preferencial? (s/n): ").strip().lower() == "s",
    }
    r = ejecutar_graphql(mutation, {"datos": datos})["procesarDeposito"]
    print(f"ID transacción : {r['idTransaccion']}")
    print(f"Nuevo saldo    : S/ {r['nuevoSaldo']:,.2f}")
    print(f"Estado         : {r['estado']}")
    print(f"Mensaje        : {r['mensaje']}")


def op7_foto_cliente():
    mutation = """
    mutation ($dni: String!, $imagenBase64: String!) {
      subirFotoCliente(dni: $dni, imagenBase64: $imagenBase64)
    }"""
    dni = input("DNI del cliente: ")
    ruta = input("Ruta de la imagen (JPG o PNG): ").strip().strip('"')
    with open(ruta, "rb") as archivo:
        imagen_base64 = base64.b64encode(archivo.read()).decode("utf-8")
    print(f"Enviando imagen ({len(imagen_base64)} caracteres en Base64)...")
    data = ejecutar_graphql(mutation, {"dni": dni, "imagenBase64": imagen_base64})
    print(data["subirFotoCliente"])


def op8_estado_cuenta():
    query = """
    query ($numeroCuenta: String!, $periodo: String!) {
      emitirEstadoCuenta(numeroCuenta: $numeroCuenta, periodo: $periodo)
    }"""
    variables = {
        "numeroCuenta": input("Número de cuenta (ej. 001-1234567): "),
        "periodo": input("Mes/año (ej. 11/2026): "),
    }
    data = ejecutar_graphql(query, variables)
    with open("estado_cuenta_descargado.pdf", "wb") as archivo:
        archivo.write(base64.b64decode(data["emitirEstadoCuenta"]))
    print("PDF recibido y guardado como estado_cuenta_descargado.pdf")


OPCIONES = {
    "1": ("Verificar conectividad (Query)", op1_conectividad),
    "2": ("Consultar tipo de cambio (Query)", op2_tipo_cambio),
    "3": ("Generar ticket de turno (Mutation)", op3_ticket_turno),
    "4": ("Validar fecha de vencimiento (Query)", op4_vencimiento),
    "5": ("Resumen de transacciones (Query)", op5_transacciones),
    "6": ("Procesar depósito (Mutation)", op6_deposito),
    "7": ("Subir foto del cliente (Mutation)", op7_foto_cliente),
    "8": ("Emitir estado de cuenta en PDF (Query)", op8_estado_cuenta),
}


def menu():
    global URL
    ip = input("IP del servidor (Enter = 127.0.0.1): ").strip() or "127.0.0.1"
    URL = f"http://{ip}:8000/graphql"
    print(f"Endpoint GraphQL: {URL}")

    while True:
        print("\n===== SUCURSAL - CLIENTE GRAPHQL =====")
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
            OPCIONES[opcion][1]()
        except RuntimeError as e:
            print(f"El servidor devolvió un error: {e}")
        except (ValueError, FileNotFoundError) as e:
            print(f"Dato inválido: {e}")
        except requests.exceptions.ConnectionError:
            print("No se pudo conectar con el servidor. Revise la IP y que el servidor esté encendido.")


if __name__ == "__main__":
    menu()