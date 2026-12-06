import logging
import socket
from wsgiref.simple_server import make_server

from spyne import Application
from spyne.protocol.soap import Soap11
from spyne.server.wsgi import WsgiApplication

from services.banco_service import BancoCentralService

logging.basicConfig(level=logging.INFO)

application = Application(
    [BancoCentralService],
    tns="banco.central.soap",
    in_protocol=Soap11(validator="lxml"),
    out_protocol=Soap11()
)

# Se amplía el tamaño máximo de petición para recibir imágenes en Base64
wsgi_app = WsgiApplication(application, max_content_length=20 * 1024 * 1024)


def obtener_ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    HOST = "0.0.0.0"
    PORT = 8000
    ip_local = obtener_ip_local()

    # El contrato WSDL publica la IP de la red local, no 127.0.0.1,
    # para que la sucursal (otra PC) envíe sus peticiones a esta máquina
    wsgi_app.doc.wsdl11.build_interface_document(f"http://{ip_local}:{PORT}/")

    print("========== Servidor SOAP - Banco Financiero del Centro ==========")
    print(f"Escuchando en {HOST}:{PORT} (toda la red local)")
    print(f"WSDL para la red local: http://{ip_local}:{PORT}/?wsdl")
    print("=================================================================")

    server = make_server(HOST, PORT, wsgi_app)
    server.serve_forever()