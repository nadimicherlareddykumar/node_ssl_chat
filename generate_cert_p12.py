import datetime
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization import pkcs12

def generate_key():
    return rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )

def save_key(key, filename):
    with open(filename, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))

def save_cert(cert, filename):
    with open(filename, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

def generate_ca():
    print("Generating Root CA...")
    key = generate_key()
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, u"US"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"My Chat App CA"),
        x509.NameAttribute(NameOID.COMMON_NAME, u"My Chat App Root CA"),
    ])
    cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.datetime.utcnow()
    ).not_valid_after(
        datetime.datetime.utcnow() + datetime.timedelta(days=3650)
    ).add_extension(
        x509.BasicConstraints(ca=True, path_length=None), critical=True,
    ).sign(key, hashes.SHA256())

    save_key(key, "ca.key")
    save_cert(cert, "ca.crt")
    return key, cert

def generate_cert(filename_base, common_name, ca_key, ca_cert, is_server=False):
    print(f"Generating {filename_base} certificate...")
    key = generate_key()
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, u"US"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"My Chat App"),
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])
    
    builder = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        ca_cert.subject
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.datetime.utcnow()
    ).not_valid_after(
        datetime.datetime.utcnow() + datetime.timedelta(days=365)
    )

    if is_server:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([x509.DNSName(u"localhost")]),
            critical=False,
        )

    cert = builder.sign(ca_key, hashes.SHA256())

    save_key(key, f"{filename_base}.key")
    save_cert(cert, f"{filename_base}.crt")
    return key, cert

def create_p12(key, cert, ca_cert, filename):
    print(f"Creating PKCS#12 file: {filename}...")
    p12 = pkcs12.serialize_key_and_certificates(
        name=b"My Chat Client",
        key=key,
        cert=cert,
        cas=[ca_cert],
        encryption_algorithm=serialization.BestAvailableEncryption(b"password")
    )
    with open(filename, "wb") as f:
        f.write(p12)

if __name__ == "__main__":
    ca_key, ca_cert = generate_ca()
    generate_cert("server", u"localhost", ca_key, ca_cert, is_server=True)
    client_key, client_cert = generate_cert("client", u"client_user", ca_key, ca_cert, is_server=False)
    
    # Generate P12 for browser
    create_p12(client_key, client_cert, ca_cert, "client.p12")
    
    print("All certificates generated successfully.")
    print("IMPORTANT: Import 'client.p12' into your browser/system with password: 'password'")
