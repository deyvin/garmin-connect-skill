#!/usr/bin/env python3
"""Cliente mínimo da Garmin Connect Personal API (só stdlib).

Uso:
  python3 scripts/garmin.py token                      # testa a key e mostra validade do token
  python3 scripts/garmin.py get <rota> [k=v ...]       # GET em uma rota, imprime JSON
  python3 scripts/garmin.py download <activityId> [arquivo.zip]

Exemplos:
  python3 scripts/garmin.py get /usersummary-service/usersummary/daily calendarDate=2026-12-16
  python3 scripts/garmin.py get /activitylist-service/activities/search/activities limit=5
  python3 scripts/garmin.py get /hrv-service/hrv/2026-12-16

Variáveis de ambiente:
  GARMIN_API_KEY    (obrigatória) Personal API key gerada no Garmin Connect
  GARMIN_REGION     "com" (padrão) ou "cn" para contas da Garmin China
  GARMIN_TOKEN_CACHE caminho do cache do token (padrão ~/.cache/garmin-connect/token.json)
"""
import json
import os
import shutil
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

REGION = os.environ.get("GARMIN_REGION", "com").strip().lower()
BASE_URL = f"https://personal.connectapi.garmin.{'cn' if REGION == 'cn' else 'com'}"
TOKEN_PATH = "/personalapitoken-service/personal-api/personal-api-key/token"
CACHE = os.path.expanduser(
    os.environ.get("GARMIN_TOKEN_CACHE", "~/.cache/garmin-connect/token.json")
)
# O token vale 24h; renovamos com folga.
DEFAULT_TTL = 23 * 3600


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def _http_curl(method, url, headers):
    """Fallback para Pythons com SSL antigo (ex.: python3 do macOS com LibreSSL).
    Headers vão por stdin (-K -) para a key não aparecer na lista de processos."""
    if not shutil.which("curl"):
        die("Python sem suporte a TLS moderno e curl não encontrado.")
    cfg = "".join(
        'header = "%s: %s"\n' % (k, v.replace("\\", "\\\\").replace('"', '\\"'))
        for k, v in headers.items()
    )
    with tempfile.NamedTemporaryFile() as out:
        p = subprocess.run(
            ["curl", "-sS", "-X", method, "-K", "-", "-o", out.name, "-w", "%{http_code}",
             "--max-time", "60", url],
            input=cfg.encode(), capture_output=True,
        )
        if p.returncode != 0:
            die(f"curl falhou: {p.stderr.decode('utf-8', 'replace').strip()}")
        with open(out.name, "rb") as f:
            return int(p.stdout.decode().strip() or 0), {}, f.read()


def http(method, url, headers, data=None):
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()
    except urllib.error.URLError as e:
        if isinstance(e.reason, ssl.SSLError):
            return _http_curl(method, url, headers)
        die(f"Erro de rede: {e.reason}")


def _extract_token(body):
    """A doc não publica o schema da resposta: aceita JSON com nomes comuns ou texto puro."""
    text = body.decode("utf-8", "replace").strip()
    try:
        obj = json.loads(text)
    except ValueError:
        return text, None
    if isinstance(obj, str):
        return obj, None
    for k in ("access_token", "accessToken", "token"):
        if obj.get(k):
            ttl = obj.get("expires_in") or obj.get("expiresIn")
            return obj[k], int(ttl) if ttl else None
    die(f"Resposta do endpoint de token sem access_token reconhecível. Campos: {list(obj)}")


def fetch_token(force=False):
    if not force and os.path.exists(CACHE):
        try:
            c = json.load(open(CACHE))
            if c.get("base") == BASE_URL and c.get("exp", 0) > time.time() + 60:
                return c["token"], c["exp"]
        except (ValueError, KeyError, OSError):
            pass
    key = os.environ.get("GARMIN_API_KEY", "").strip()
    if not key:
        die("GARMIN_API_KEY não definida. Veja o README.")
    status, _, body = http(
        "POST", BASE_URL + TOKEN_PATH, {"Authorization": f"ApiKey {key}", "Accept": "application/json"}, b""
    )
    if status != 200:
        die(f"Falha ao obter token (HTTP {status}): {body[:300].decode('utf-8', 'replace')}\n"
            "Key expirada, apagada ou região errada (GARMIN_REGION)?")
    token, ttl = _extract_token(body)
    exp = time.time() + min(ttl or DEFAULT_TTL, DEFAULT_TTL)
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    fd = os.open(CACHE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"base": BASE_URL, "token": token, "exp": exp}, f)
    return token, exp


def call(path, params=None, accept="application/json"):
    if not path.startswith("/"):
        path = "/" + path
    url = BASE_URL + path
    if params:
        url += "?" + urllib.parse.urlencode(params, doseq=True)
    for attempt in (0, 1):
        token, _ = fetch_token(force=attempt == 1)
        status, headers, body = http("GET", url, {"Authorization": f"Bearer {token}", "Accept": accept})
        if status != 401:
            return status, headers, body
    return status, headers, body


def parse_params(args):
    params = {}
    for a in args:
        if "=" not in a:
            die(f"Parâmetro inválido '{a}', use chave=valor")
        k, v = a.split("=", 1)
        params.setdefault(k, []).append(v)  # permite repetir (ex.: requiredField)
    return params


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return
    cmd = argv[1]
    if cmd == "token":
        _, exp = fetch_token(force=True)
        print(json.dumps({"ok": True, "base_url": BASE_URL,
                          "expires_at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(exp))}))
    elif cmd == "get":
        if len(argv) < 3:
            die("Uso: garmin.py get <rota> [chave=valor ...]")
        status, _, body = call(argv[2], parse_params(argv[3:]))
        text = body.decode("utf-8", "replace")
        try:
            text = json.dumps(json.loads(text), indent=2, ensure_ascii=False)
        except ValueError:
            pass
        print(text)
        if status >= 400:
            die(f"HTTP {status}", 2)
    elif cmd == "download":
        if len(argv) < 3:
            die("Uso: garmin.py download <activityId> [arquivo.zip]")
        aid = argv[2]
        out = argv[3] if len(argv) > 3 else f"activity_{aid}.zip"
        status, _, body = call(f"/download-service/files/activity/{aid}", accept="*/*")
        if status != 200:
            die(f"HTTP {status}: {body[:300].decode('utf-8', 'replace')}", 2)
        with open(out, "wb") as f:
            f.write(body)
        print(json.dumps({"ok": True, "file": out, "bytes": len(body)}))
    else:
        die(f"Comando desconhecido: {cmd}")


if __name__ == "__main__":
    main(sys.argv)
