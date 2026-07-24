# Corporate Proxy SSL Certificate Fix for Docker Builds & AWS CLI

## Understanding the Problem: Why Do We Get SSL Errors?

### Normal HTTPS Connection (without corporate proxy)

```
Your Machine ──── HTTPS ────► pypi.org / AWS
                                │
                Certificate signed by:
                DigiCert, Let's Encrypt, etc.
                (trusted by all systems by default)
```

In a normal setup, when you visit `https://pypi.org` or call an AWS API, the server presents a certificate signed by a well-known Certificate Authority (CA) like DigiCert. Every operating system and tool ships with a bundle of trusted CAs, so verification succeeds.

### Your Connection at Computacenter (Corporate Network)

```
Your Machine ──── HTTPS ────► Cisco Secure Access Proxy ──── HTTPS ────► pypi.org / AWS
                                      │
                        Intercepts traffic, decrypts it,
                        inspects it, re-encrypts it with
                        its OWN certificate signed by:
                        "Cisco Secure Access Root CA"
```

Computacenter uses **Cisco Secure Access** as a TLS-intercepting proxy (also called SSL inspection or MITM proxy). Here's what happens step by step:

1. You request `https://pypi.org`
2. The **Cisco Secure Access** proxy intercepts the connection
3. It connects to pypi.org on your behalf, gets the real response
4. It **generates a fake certificate** for `pypi.org` signed by its own CA ("Cisco Secure Access Root CA")
5. It sends the response back to you with this fake certificate

This is called **TLS inspection** — it's a legitimate corporate security practice used to:
- Scan for malware in downloads
- Enforce data loss prevention (DLP) policies
- Block access to unauthorized sites
- Monitor for security threats

### Why Your Browser Works But Developer Tools Don't

Computacenter IT installed the **Cisco Secure Access Root CA** into your macOS System Keychain. So:

| Tool | CA Bundle Source | Knows about Cisco CA? | Result |
|------|---|---|---|
| Safari, Chrome, curl | macOS System Keychain | ✅ Yes (IT installed it) | Works |
| Python (pip, boto3, AWS CLI) | `certifi/cacert.pem` (own bundle) | ❌ No | **SSL ERROR** |
| Docker containers | `/etc/ssl/certs/ca-certificates.crt` | ❌ No | **SSL ERROR** |
| Node.js | Compiled-in Mozilla bundle | ❌ No | **SSL ERROR** |

When pip or AWS CLI sees a certificate signed by "Cisco Secure Access Root CA", it says:
> *"I don't know who that is → CERTIFICATE_VERIFY_FAILED"*

### The Certificate Trust Chain

```
┌─────────────────────────────────────────────────────────────────┐
│ Certificate Trust Chain (Cisco Secure Access)                    │
├─────────────────────────────────────────────────────────────────┤
│ 4. Cisco Secure Access Root CA (self-signed, TRUST ANCHOR)      │ ← installed by IT in Keychain
│ 3. Cisco Secure Access Primary SubCA (signed by Root)           │ ← we add these to
│ 2. Cisco Secure Access Secondary SubCA (signed by Primary)      │    pip/docker/aws-cli
│ 1. Leaf cert for pypi.org (signed by Secondary)                 │ ← generated on-the-fly by proxy
└─────────────────────────────────────────────────────────────────┘
```

### What We Did to Fix It

We exported the Cisco certificate chain and added it to each tool's trust store:
- **Docker containers** → appended to `/etc/ssl/certs/ca-certificates.crt` inside the image
- **AWS CLI** → `ca_bundle` setting in `~/.aws/config` pointing to a combined CA bundle
- **Python venv** → appended to `certifi/cacert.pem`

### Why This Is NOT a Security Risk

- You're trusting a certificate that **your company's IT already trusts** on your machine
- You're **not** disabling SSL — you're extending trust to a known corporate CA
- The alternative (`--trusted-host`, `verify=False`) would disable SSL entirely, which IS dangerous
- This is the standard approach recommended by AWS, Docker, and Python documentation for corporate environments

### When Will This Break?

- If Cisco rotates the Root CA (unlikely — current one is valid until 2099)
- If Computacenter switches to a different proxy vendor
- If you recreate your Python venv (certifi gets reinstalled fresh)
- If intermediate certificates rotate (they have shorter lifetimes, ~11 days)

In those cases, just re-run the steps below to regenerate the certificate bundle.

---

## The Error Messages

You'll see these errors when the fix is needed:

**Docker build (pip install):**
```
SSL: CERTIFICATE_VERIFY_FAILED - unable to get local issuer certificate
ERROR: Could not find a version that satisfies the requirement flask (from versions: none)
```

**AWS CLI:**
```
SSL validation failed for https://sts.us-east-1.amazonaws.com/ [SSL: CERTIFICATE_VERIFY_FAILED]
certificate verify failed: unable to get local issuer certificate (_ssl.c:1032)
```

---

## Is This Safe?

**Yes** — this is the recommended best practice for corporate environments:

- You are **not** disabling SSL verification (which would be insecure)
- You are adding your company's legitimate CA certificate to the container's trust store
- This is the same mechanism your host OS uses — the container simply needs the same trust chain
- The alternative (`--trusted-host`) bypasses SSL entirely and is **not recommended** for production

### Security Considerations

- **DO NOT** commit the `corporate-ca.crt` file to public repositories — add it to `.gitignore`
- The certificate is not a secret (it's a public CA cert), but it reveals your corporate infrastructure
- If you share this project externally, document that the cert file must be generated locally

## How It Works

```
Host (macOS)                    Docker Container
┌─────────────────┐            ┌─────────────────────────┐
│ System Keychain │            │ /etc/ssl/certs/         │
│ ✓ Cisco Root CA │            │   ca-certificates.crt   │
│ ✓ CC Root CA    │            │   + corporate-ca.crt    │
└─────────────────┘            └─────────────────────────┘
        │                                │
        ▼                                ▼
  pip works ✓                      pip works ✓
```

## Step-by-Step Guide

### Step 1: Identify the Intercepting Proxy Certificate

Run this from your host machine to see which CA is signing HTTPS traffic:

```bash
echo | openssl s_client -connect pypi.org:443 -showcerts 2>/dev/null | openssl x509 -noout -issuer
```

Expected output (example):
```
issuer=O=Cisco, CN=Cisco Secure Access Secondary SubCA p-euc110-SG
```

### Step 2: Export the Full Certificate Chain

Extract all certificates in the chain served by the proxy:

```bash
echo | openssl s_client -connect pypi.org:443 -showcerts 2>/dev/null \
  | awk '/BEGIN CERTIFICATE/,/END CERTIFICATE/{print}' > corporate-ca.crt
```

### Step 3: Append the Root CA from macOS Keychain

The chain from Step 2 may not include the root CA. Export it from the System Keychain:

```bash
security find-certificate -a -c "Cisco Secure Access Root CA" -p /Library/Keychains/System.keychain >> corporate-ca.crt
```

> **Tip:** If you're unsure which root CA to export, list all corporate certs:
> ```bash
> security find-certificate -a /Library/Keychains/System.keychain | grep "alis" | sort -u
> ```

### Step 4: Verify the Certificate Bundle

```bash
grep -c "BEGIN CERTIFICATE" corporate-ca.crt
```

You should see 3-4 certificates (leaf + intermediates + root).

### Step 5: Place the Certificate in Your Project

Copy the file to the Docker build context (same directory as the Dockerfile):

```bash
cp corporate-ca.crt backend-flask/corporate-ca.crt
```

### Step 6: Update the Dockerfile

Add these lines **before** any `RUN` command that needs internet access (e.g., `pip install`, `apt-get`):

```dockerfile
# Install corporate CA certificates for SSL verification behind proxy
COPY corporate-ca.crt /tmp/corporate-ca.crt
RUN cat /tmp/corporate-ca.crt >> /etc/ssl/certs/ca-certificates.crt
ENV REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
ENV PIP_CERT=/etc/ssl/certs/ca-certificates.crt
ENV SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt
```

### Step 7: Add to .gitignore

```bash
echo "corporate-ca.crt" >> .gitignore
```

### Step 8: Rebuild Without Cache

```bash
docker compose build --no-cache backend-flask
```

## Troubleshooting

### Certificate has expired or changed

Corporate proxy certificates rotate. If builds start failing again:

```bash
# Re-export the chain
echo | openssl s_client -connect pypi.org:443 -showcerts 2>/dev/null \
  | awk '/BEGIN CERTIFICATE/,/END CERTIFICATE/{print}' > backend-flask/corporate-ca.crt

# Append root CA
security find-certificate -a -c "Cisco Secure Access Root CA" -p /Library/Keychains/System.keychain \
  >> backend-flask/corporate-ca.crt

# Rebuild
docker compose build --no-cache backend-flask
```

### Different base images

The CA bundle path varies by base image:

| Base Image | CA Bundle Path |
|---|---|
| Debian/Ubuntu (`slim-buster`) | `/etc/ssl/certs/ca-certificates.crt` |
| Alpine | `/etc/ssl/certs/ca-certificates.crt` |
| Red Hat/CentOS | `/etc/pki/tls/certs/ca-bundle.crt` |
| Amazon Linux | `/etc/pki/tls/certs/ca-bundle.crt` |

### Node.js containers (frontend)

For Node.js, set `NODE_EXTRA_CA_CERTS`:

```dockerfile
COPY corporate-ca.crt /tmp/corporate-ca.crt
ENV NODE_EXTRA_CA_CERTS=/tmp/corporate-ca.crt
```

### Working from home / off-VPN

If you're not behind the corporate proxy, the `corporate-ca.crt` is simply ignored (extra trusted CAs don't cause issues). The build will work regardless.

## AWS CLI SSL Fix

The same proxy also intercepts AWS API calls. The AWS CLI uses Python's `certifi` bundle, so it needs the same fix.

### Option A: `ca_bundle` in `~/.aws/config` (permanent, per-profile)

Add to your profile in `~/.aws/config`:

```ini
[default]
ca_bundle = /Users/Shrikant.Gutte@computacenter.com/.aws/certs/ca-bundle.crt
```

### Option B: `AWS_CA_BUNDLE` environment variable (universal)

Add to your `~/.zshrc` or `~/.bashrc`:

```bash
export AWS_CA_BUNDLE="$HOME/.aws/certs/ca-bundle.crt"
```

### How the combined bundle was created

```bash
mkdir -p ~/.aws/certs

# Export macOS system root CAs
security export -t certs -f pemseq -k /System/Library/Keychains/SystemRootCertificates.keychain -o /tmp/system-cas.pem

# Combine system CAs + corporate proxy CAs
cat /tmp/system-cas.pem backend-flask/corporate-ca.crt > ~/.aws/certs/ca-bundle.crt
```

### Python venv (for AWS SDK / boto3)

If using `boto3` directly in a venv, append the corporate certs to certifi's bundle:

```bash
cat backend-flask/corporate-ca.crt >> $(python3 -c "import certifi; print(certifi.where())")
```

> **Note:** This is lost when `certifi` is upgraded. The `AWS_CA_BUNDLE` env var or `ca_bundle` config is more durable.

---

## Quick Reference Script

Save this as `generate-corporate-ca.sh` to regenerate the cert bundle anytime:

```bash
#!/usr/bin/env bash
# Generates corporate-ca.crt for Docker builds behind Computacenter/Cisco proxy

OUTPUT="backend-flask/corporate-ca.crt"

echo "Extracting proxy certificate chain from pypi.org..."
echo | openssl s_client -connect pypi.org:443 -showcerts 2>/dev/null \
  | awk '/BEGIN CERTIFICATE/,/END CERTIFICATE/{print}' > "$OUTPUT"

echo "Appending Cisco Secure Access Root CA from Keychain..."
security find-certificate -a -c "Cisco Secure Access Root CA" -p /Library/Keychains/System.keychain >> "$OUTPUT"

echo "Done. Certificates in bundle:"
grep -c "BEGIN CERTIFICATE" "$OUTPUT"
```
