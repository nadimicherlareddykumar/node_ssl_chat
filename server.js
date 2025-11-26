const fs = require('fs');
const https = require('https');
const express = require('express');
const socketIo = require('socket.io');

const app = express();

// Load Certificates
const options = {
    key: fs.readFileSync('server.key'),
    cert: fs.readFileSync('server.crt'),
    ca: fs.readFileSync('ca.crt'), // Trust store
    requestCert: false,            // Do not ask for client cert
    rejectUnauthorized: false      // Allow connection without cert
};

// Serve static files from 'public' directory
app.use(express.static('public'));

// Create HTTPS Server
const server = https.createServer(options, app);

// Initialize Socket.io
const io = socketIo(server);

io.on('connection', (socket) => {
    console.log('A user connected');

    socket.on('chat message', (msg) => {
        // msg should be { user: 'Name', text: 'Hello' }
        const fullMsg = {
            user: msg.user,
            text: msg.text,
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        };
        console.log(`${fullMsg.user}: ${fullMsg.text}`);
        io.emit('chat message', fullMsg);
    });

    socket.on('disconnect', () => {
        console.log('User disconnected');
    });
});

const PORT = 8443;
server.listen(PORT, () => {
    console.log(`Secure Server running at https://localhost:${PORT}`);
    console.log('Standard HTTPS enabled. Client certificate NOT required.');
});
