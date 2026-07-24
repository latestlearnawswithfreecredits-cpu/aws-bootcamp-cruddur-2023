# Week 2 — Distributed Tracing

## AWS X-Ray Setup & Troubleshooting

### What we did

Instrumented the Cruddur `backend-flask` app with AWS X-Ray and fixed all issues preventing traces from appearing in CloudWatch.

---

### Step 1 — App instrumentation (already in place)

`backend-flask/app.py` was instrumented with the X-Ray SDK:

```python
from aws_xray_sdk.core import xray_recorder
from aws_xray_sdk.ext.flask.middleware import XRayMiddleware

xray_url = os.getenv("AWS_XRAY_URL", "http://localhost:2000")
xray_recorder.configure(service='backend-flask', daemon_address=xray_url.replace('http://', ''))
XRayMiddleware(app, xray_recorder)
```

Routes were decorated with `@xray_recorder.capture(...)` to create subsegments:

```python
@app.route("/api/activities/home", methods=['GET'])
@xray_recorder.capture('activities_home')
def data_home():
    ...
```

---

### Step 2 — Create X-Ray Group in AWS

```bash
aws xray create-group \
  --group-name "Cruddur" \
  --filter-expression "service(\"backend-flask\")" \
  --region eu-central-1
```

---

### Step 3 — Create Sampling Rule

Using `aws/json/xray.json`:

```json
{
  "SamplingRule": {
    "RuleName": "Cruddur",
    "ResourceARN": "*",
    "Priority": 9000,
    "FixedRate": 0.1,
    "ReservoirSize": 5,
    "ServiceName": "backend-flask",
    "ServiceType": "*",
    "Host": "*",
    "HTTPMethod": "*",
    "URLPath": "*",
    "Version": 1
  }
}
```

```bash
aws xray create-sampling-rule \
  --cli-input-json file://aws/json/xray.json \
  --region eu-central-1
```

---

### Step 4 — Fix: AWS credentials not reaching xray-daemon container

**Problem:** `docker logs` on the xray-daemon showed:

```
failed to refresh cached credentials, no EC2 IMDS role found
```

The container was trying to find credentials via EC2 instance metadata (`169.254.169.254`), which doesn't exist on a local machine.

**Root cause:** `docker-compose.yaml` was passing credentials via `${AWS_ACCESS_KEY_ID}` host env vars, but those were not exported in the shell. The `env_file` pointing to `backend-flask/.env` was already present but the redundant `environment` block with empty interpolated values was taking precedence.

**Fix:** Removed the `environment` block from the `xray-daemon` service in `docker-compose.yaml` and relied solely on `env_file`:

```yaml
xray-daemon:
  image: "amazon/aws-xray-daemon"
  user: root
  env_file:
    - ./backend-flask/.env
  volumes:
    - ./backend-flask/corporate-ca.crt:/tmp/corporate-ca.crt:ro
  entrypoint: ["/bin/sh", "-c", "cat /tmp/corporate-ca.crt >> /etc/pki/tls/certs/ca-bundle.crt && exec /xray -o -b xray-daemon:2000"]
  ports:
    - 2000:2000/udp
```

Restarted the container:

```bash
docker-compose up -d --force-recreate xray-daemon
```

Confirmed fix by checking logs:

```bash
docker logs aws-bootcamp-cruddur-2023-xray-daemon-1 -f
# Expected: Successfully sent batch of 1 segments
```

---

### Step 5 — Fix: Hardcoded AWS credentials in git history

**Problem:** GitHub push protection blocked the push — AWS Access Key IDs and Secret Access Keys were hardcoded in:
- `backend-flask/.env`
- `docker-compose.yaml`
- `docker-compose.dev.yaml`
- `.devcontainer/docker-compose.dev.yaml`

**Fix:**
1. Replaced all hardcoded credentials with `${AWS_ACCESS_KEY_ID}` / `${AWS_ACCESS_KEY_ID}` references
2. Added `backend-flask/.env` to `.gitignore`
3. Rewrote git history using `git filter-branch` to scrub secrets from all commits
4. Force pushed the clean history

```bash
git filter-branch --force --tree-filter '...' HEAD
git push --force origin main
```

> ⚠️ All exposed keys were rotated immediately in AWS IAM after discovery.

---

### Step 6 — View traces in CloudWatch

1. Go to **CloudWatch** → **X-Ray traces** → **Traces** in `eu-central-1`
2. Hit `http://localhost:4567/api/activities/home` to generate trace data
3. Traces appear within ~30 seconds

> Note: AWS X-Ray no longer has a standalone console — it is now fully integrated into CloudWatch under **X-Ray traces**.

---

### activate python venv (local dev reference)

```bash
source venv/bin/activate
```
