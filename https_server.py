"""
Serves index.html over HTTPS on your local network so iOS Safari
will grant Motion & Orientation permission (it refuses on plain HTTP).

One-time setup:
    openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/CN=localhost"

Run:
    python https_server.py

Then on your iPhone, visit:
    https://<THIS-PC-IP>:8443
Safari will warn the cert isn't trusted -> tap "Show Details" -> "visit this website".
That's expected and fine for a local dev cert.
"""

import http.server
import ssl
import os

PORT = 8443
CERT_FILE = "cert.pem"
KEY_FILE = "key.pem"


def main():
    if not (os.path.exists(CERT_FILE) and os.path.exists(KEY_FILE)):
        print("Missing cert.pem/key.pem. Generate them first with:\n")
        print('  openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem '
              '-days 365 -nodes -subj "/CN=localhost"\n')
        return

    handler = http.server.SimpleHTTPRequestHandler
    httpd = http.server.HTTPServer(("0.0.0.0", PORT), handler)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=CERT_FILE, keyfile=KEY_FILE)
    httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

    print(f"Serving HTTPS on https://0.0.0.0:{PORT}  (open on phone as https://<PC-IP>:{PORT})")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
