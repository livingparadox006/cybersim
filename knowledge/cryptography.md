# Cryptography

## Cryptography in Cyber Security

Cryptography is the science of protecting information by converting readable data (plaintext) into unreadable data (ciphertext) using mathematical algorithms and keys.

In cyber security, cryptography protects:

- Passwords
- Bank transactions
- Emails
- Websites
- Cloud data
- Digital identities

## Types of Cryptography

1. Symmetric Key Cryptography
2. Asymmetric Key Cryptography

## 1. Symmetric Encryption

**Concept:** In symmetric encryption, the same key is used for both encryption and decryption.

### DES (Data Encryption Standard)

**Overview:** DES was developed by IBM and adopted by the National Institute of Standards and Technology as a standard.

**Features:**

- Block size: 64 bits
- Key size: 56 bits
- Symmetric encryption
- Developed in 1977

Plaintext (64 bits) → 16 Encryption Rounds → Ciphertext (64 bits)

### 3DES (Triple DES)

**Why 3DES?** DES became vulnerable, so engineers applied DES three times.

Plaintext → DES Encryption → DES Decryption → DES Encryption → Ciphertext

### AES (Advanced Encryption Standard)

AES is the most widely used encryption algorithm today.

| AES Version | Key Size |
|---|---|
| AES-128 | 128 bits |
| AES-192 | 192 bits |
| AES-256 | 256 bits |

## Asymmetric Encryption

### RSA (Rivest-Shamir-Adleman)

**Overview:** RSA is the most famous public-key algorithm.

Named after:

- Ron Rivest
- Adi Shamir
- Leonard Adleman

**How RSA Works**

1. Generate two large prime numbers.
2. Create Public Key.
3. Create Private Key.
4. Encrypt with Public Key.
5. Decrypt with Private Key.

### ECC (Elliptic Curve Cryptography)

**Overview:** ECC is a modern alternative to RSA. Uses advanced mathematics based on elliptic curves.

**Uses of ECC:**

- Mobile banking
- Cryptocurrency wallets
- SSL/TLS certificates
- IoT devices
- Smart cards

## Hashing

Hashing is a process that converts data of any size into a fixed-size value called a hash or message digest.

### MD5 (Message Digest Algorithm 5)

### SHA (Secure Hash Algorithm)

SHA is a family of secure hash algorithms designed by the National Security Agency and standardized by the National Institute of Standards and Technology.

## Digital Signatures

A Digital Signature is a cryptographic technique used to verify:

1. Who sent the message (Authentication)
2. Message was not modified (Integrity)
3. Sender cannot deny sending it (Non-Repudiation)

Think of it as an electronic version of a handwritten signature, but much more secure.

**Advantages:**

- Authentication — Confirms sender identity.
- Integrity — Detects changes.
- Non-Repudiation — Sender cannot deny sending.

**Uses:**

- Email Security
- E-Commerce
- Software Signing
- Government Documents
- Banking Transactions

## Public Key Infrastructure (PKI)

PKI is a framework that manages:

- Public Keys
- Private Keys
- Digital Certificates
- Certificate Authorities

PKI creates trust between communicating parties.

## SSL (Secure Sockets Layer)

SSL is an older security protocol used to secure communication over the Internet. It encrypts data between Browser ↔ Web Server.

## TLS (Transport Layer Security)

TLS is the modern version of SSL. Used to:

- Encrypt data
- Verify identity
- Protect integrity

Today when people say SSL certificate, they actually mean TLS certificate.

## HTTPS (HyperText Transfer Protocol Secure)

HTTPS is HTTP + TLS. Used for secure website communication.
