import socket
import ssl
import time
import threading

def run_client():
    time.sleep(2) # Wait for server
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations("ca.crt")
    context.load_cert_chain(certfile="client.crt", keyfile="client.key")
    
    # Node.js default HTTPS port in our code is 8443
    try:
        raw_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        conn = context.wrap_socket(raw_socket, server_hostname='localhost')
        conn.connect(('localhost', 8443))
        print("Node.js mTLS Test Client connected successfully!")
        
        # Send a simple HTTP GET to verify
        request = b"GET / HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n"
        conn.send(request)
        response = conn.recv(1024)
        first_line = response.split(b'\r\n')[0]
        print(f"Server Response Header: {first_line}")
        conn.close()
    except Exception as e:
        print(f"Node.js mTLS Test Client error: {e}")

if __name__ == "__main__":
    run_client()
