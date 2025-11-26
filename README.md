# node_ssl_chat

A simple secure chat prototype using Node.js, HTTPS and Socket.io. The project includes scripts to generate a local root CA, server and client certificates, and a PKCS#12 file you can import into a browser for client certificate testing.

This repository is intended as a small demo and learning project for TLS and optional mTLS (mutual TLS / client certificate authentication).

## Contents (repo snapshot)

- `server.js` — Node.js HTTPS + Socket.io server. Currently serves the `public/` folder and accepts HTTPS connections on port `8443`.
- `generate_cert_p12.py` — Python script (uses the `cryptography` package) to generate:
  - `ca.key`, `ca.crt` (root CA)
  - `server.key`, `server.crt` (server certificate)
  - `client.key`, `client.crt` (client certificate)
  - `client.p12` (PKCS#12 archive containing client certificate and key; encrypted with password `password`)
- `test_node_mtls.py` — Simple Python TLS client that attempts an mTLS connection to the Node server (connects to `localhost:8443`).
- `package.json` / `package-lock.json` — Node dependencies (express, socket.io).
- `public/` — static web root (empty in repo). Use `public/index.html` for a basic browser client (example provided below).

## Quickstart (local development)

Prerequisites:
- Node.js (recommend Node 18+)
- Python 3 (for cert generation)
- Python package: `cryptography` (install with pip if needed)
- A browser (to import `client.p12` if you want to test client certs in the browser)

1. Clone the repo
   - git clone <repo-url>
2. Install Node dependencies
   - npm install
3. Generate certificates (run from repo root)
   - python3 -m pip install cryptography   # if you don't have it
   - python3 generate_cert_p12.py
   This creates `ca.crt`, `server.key`, `server.crt`, `client.key`, `client.crt`, and `client.p12`.
   IMPORTANT: `client.p12` password is `password` (printed by the script).
4. Run the server
   - node server.js
   Server listens on https://localhost:8443

5. Open browser
   - If you want to connect via the browser, import `client.p12` into your browser (or OS) and trust `ca.crt` (add to trusted roots for local testing). Then open https://localhost:8443
   - If you did not import the client certificate, the server as provided accepts connections without a client certificate (see notes below).

6. Run the Python mTLS test client (optional)
   - python3 test_node_mtls.py
   The test client uses `client.crt`/`client.key` and `ca.crt` and connects to `localhost:8443`.

## How the server uses TLS

In `server.js` the HTTPS options are:

- key: `server.key`
- cert: `server.crt`
- ca: `ca.crt` (trust store)
- requestCert: false
- rejectUnauthorized: false

This configuration enables HTTPS but does NOT require client certificates — this is convenient for development. If you want strict mutual TLS (require client certs), change the options:

- set `requestCert: true`
- set `rejectUnauthorized: true`

And validate the certificate server-side (example snippet below).

## Enabling and validating mTLS in server.js

To require client certificates and disconnect unauthorized clients, set options and add a check when a socket connects:

Example (snippet to adapt in `server.js`):

// HTTPS options
const options = {
  key: fs.readFileSync('server.key'),
  cert: fs.readFileSync('server.crt'),
  ca: fs.readFileSync('ca.crt'),
  requestCert: true,            // ask for client certificate
  rejectUnauthorized: true      // only allow authorized clients
};

// later, in io.on('connection', ...)
io.on('connection', (socket) => {
  // TLS socket is available via socket.request.socket
  const tlsSocket = socket.request.socket;
  const peerCert = tlsSocket.getPeerCertificate();

  if (!tlsSocket.authorized) {
    console.log('Unauthorized client connection attempt:', peerCert);
    socket.disconnect(true); // drop the socket
    return;
  }

  console.log('Authorized client connected:', peerCert.subject);
  // proceed with chat behavior...
});

Notes:
- `tlsSocket.getPeerCertificate()` returns certificate info for logging/verification.
- Additional checks can inspect `peerCert.subject.CN` or other fields to authorize users.
- For production, use a real CA, strong keys, secure key storage, and rotate certs as appropriate.

## Security & production considerations

- Do not commit private keys to source control. This repository includes cert generation code for local testing only.
- Use a trusted CA in production or a well-managed internal CA.
- Protect the PKCS#12 password and use a strong password when creating `.p12` files.
- Consider using environment variables, secure key management (e.g., Vault), or platform-provided cert management.
- Use strong cipher suites and follow up-to-date TLS best practices (HSTS, secure cookies if using sessions, etc.).
- If enabling client certificates, ensure certificate revocation checks (CRL/OCSP) as needed.

## Example `public/index.html` (basic Socket.io client)
Place the following file at `public/index.html` (a simple chat client that connects to the Socket.io server served by `server.js`):

<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>Secure Chat (demo)</title>
    <style>
      body { font-family: Arial, sans-serif; margin: 20px; }
      #messages { list-style: none; padding: 0; max-width: 600px; }
      #messages li { margin: 5px 0; padding: 6px; background: #f1f1f1; border-radius: 4px; }
    </style>
  </head>
  <body>
    <h1>Secure Chat</h1>
    <div>
      <label>Your name: <input id="name" placeholder="Alice"></label>
    </div>
    <ul id="messages"></ul>
    <form id="form">
      <input id="input" autocomplete="off" placeholder="Type a message..." /><button>Send</button>
    </form>

    <script src="/socket.io/socket.io.js"></script>
    <script>
      const socket = io(); // connects to same host/port via HTTPS

      const form = document.getElementById('form');
      const input = document.getElementById('input');
      const messages = document.getElementById('messages');
      const nameInput = document.getElementById('name');

      socket.on('chat message', function(msg) {
        const li = document.createElement('li');
        li.textContent = `[${msg.time}] ${msg.user}: ${msg.text}`;
        messages.appendChild(li);
        window.scrollTo(0, document.body.scrollHeight);
      });

      form.addEventListener('submit', function(e) {
        e.preventDefault();
        const name = nameInput.value || 'Anonymous';
        if (input.value) {
          socket.emit('chat message', { user: name, text: input.value });
          input.value = '';
        }
      });
    </script>
  </body>
</html>
