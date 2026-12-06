import os

import grpc

import banco_pb2
import banco_pb2_grpc

PUERTO = 50051


def menu():
    ip_servidor = input("IP del servidor (Enter = 127.0.0.1): ").strip() or "127.0.0.1"
    opciones = [
        ("grpc.max_receive_message_length", 20 * 1024 * 1024),
        ("grpc.max_send_message_length", 20 * 1024 * 1024),
    ]
    canal = grpc.insecure_channel(f"{ip_servidor}:{PUERTO}", options=opciones)
    stub = banco_pb2_grpc.BancoCentralServiceStub(canal)
    print(f"Conectado al canal gRPC {ip_servidor}:{PUERTO}")

    while True:
        print("\n--- CLIENTE SUCURSAL gRPC (BANCO FINANCIERO DEL CENTRO) ---")
        print("1. Verificar Conectividad")
        print("2. Consultar Tipo de Cambio")
        print("3. Generar Ticket de Turno")
        print("4. Validar Fecha de Vencimiento")
        print("5. Resumir Lote de Transacciones")
        print("6. Procesar Depósito Complejo")
        print("7. Enviar Foto Biométrica del Cliente (Binario)")
        print("8. Descargar Estado de Cuenta PDF (Binario)")
        print("0. Salir")
        opcion = input("Seleccione operación: ").strip()

        try:
            if opcion == "1":
                suc = input("Código de sucursal (ej. SUC-HYO-01): ")
                resp = stub.VerificarConectividad(banco_pb2.ConectividadRequest(codigo_sucursal=suc))
                print("Respuesta:", resp.mensaje_bienvenida)

            elif opcion == "2":
                mon = input("Moneda (USD/EUR/BRL): ")
                resp = stub.ConsultarTipoCambio(banco_pb2.TipoCambioRequest(codigo_moneda=mon))
                print(f"Tipo de cambio {mon.upper()}: S/ {resp.valor_cambio:.2f}")

            elif opcion == "3":
                vent = int(input("Número de ventanilla: "))
                resp = stub.GenerarTicketTurno(banco_pb2.TicketRequest(id_ventanilla=vent))
                print("Ticket generado N.°:", resp.numero_turno)

            elif opcion == "4":
                fecha = input("Fecha vencimiento (YYYY-MM-DD): ")
                resp = stub.ValidarFechaVencimiento(banco_pb2.FechaRequest(fecha_iso=fecha))
                print("¿Documento vigente?:", "SI" if resp.es_vigente else "NO (VENCIDO)")

            elif opcion == "5":
                raw = input("Ingrese códigos separados por coma (ej. TX01, TX02, TX03): ")
                lista = [c.strip() for c in raw.split(",") if c.strip()]
                resp = stub.ResumirTransacciones(banco_pb2.TransaccionesRequest(codigos_tx=lista))
                for item in resp.estados_tx:
                    print("->", item)

            elif opcion == "6":
                cta = input("Cuenta origen: ")
                monto = float(input("Monto a depositar: "))
                pref = input("¿Es cuenta preferencial? (s/n): ").strip().lower() == "s"
                req = banco_pb2.DepositoRequest(cuenta_origen=cta, monto=monto, es_preferencial=pref)
                resp = stub.ProcesarDepositoComplejo(req)
                print(f"[{resp.estado}] ID: {resp.id_transaccion} | Nuevo Saldo: S/ {resp.nuevo_saldo:.2f} | {resp.mensaje}")

            elif opcion == "7":
                dni = input("DNI del cliente: ")
                ruta_img = input("Nombre de imagen local (ej. foto_cliente.jpg): ").strip().strip('"')
                if os.path.exists(ruta_img):
                    with open(ruta_img, "rb") as f:
                        datos_img = f.read()
                    req = banco_pb2.FotoRequest(dni=dni, nombre_archivo=os.path.basename(ruta_img), imagen_binaria=datos_img)
                    resp = stub.EnviarFotoCliente(req)
                    print(f"{resp.confirmacion} | Bytes recibidos: {resp.tamano_bytes} | Ruta: {resp.ruta_guardado}")
                else:
                    print("Archivo no encontrado en disco local.")

            elif opcion == "8":
                cta = input("Número de cuenta: ")
                per = input("Periodo (ej. 2026-11): ")
                resp = stub.EmitirEstadoCuenta(banco_pb2.EstadoCuentaRequest(numero_cuenta=cta, periodo=per))
                with open(resp.nombre_pdf, "wb") as f:
                    f.write(resp.archivo_pdf)
                print(f"PDF descargado exitosamente como: {resp.nombre_pdf} ({len(resp.archivo_pdf)} bytes)")

            elif opcion == "0":
                print("Hasta luego.")
                break

            else:
                print("Opción inválida.")

        except grpc.RpcError as e:
            print(f"Error de comunicación gRPC [{e.code()}]: {e.details()}")
        except ValueError as e:
            print(f"Dato inválido: {e}")


if __name__ == "__main__":
    menu()