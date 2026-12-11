#!/usr/bin/env python3
"""Credential-free template, nginx syntax and real proxy routing checks.

No Terraform init/plan, production access or app images. All resources are disposable
and owned by this run. Requires Docker Compose, nginx:stable-alpine, openssl, Python 3.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
IMAGE = "nginx:stable-alpine"


def run(*args, **kwargs):
    return subprocess.run(args, check=True, text=True, **kwargs)


def render(text, values):
    text = text.replace("$${", "__COMPOSE_OPEN__")
    for key, value in values.items():
        text = text.replace("${" + key + "}", value)
    assert "${" not in text and "%{" not in text, "unresolved Terraform template"
    return text.replace("__COMPOSE_OPEN__", "${")


def main():
    scratch = Path.home() / ".hermes/profiles/cloud/cache/scratch"
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pikacha-verify-", dir=scratch) as td:
        tmp = Path(td)
        tfvars = (ROOT / "infra/terraform.tfvars").read_text()
        tags = dict(re.findall(r'^\s*"([\w-]+)"\s*=\s*"([^"]+)"', tfvars, re.M))
        images = {'images["' + k + '"]': "ghcr.io/kennmasing-zuitt/" + k + ":" + v for k, v in tags.items()}
        for template in sorted((ROOT / "infra/apps").glob("*/compose.yaml.tftpl")):
            app = tmp / template.parent.name
            app.mkdir()
            # Synthetic values only, for pre-existing templates with required Compose interpolation.
            (app / ".env").write_text("DOCKER_MONGO_URI=mongodb://fixture/fixture\nMONGO_ROOT_USER=fixture\nMONGO_ROOT_PASSWORD=fixture\nMONGO_DB=fixture\n" if template.parent.name != "pika-cha" else "")
            target = app / "compose.yaml"
            target.write_text(render(template.read_text(), images))
            run("docker", "compose", "-f", str(target), "config", "-q")
        print("PASS: every app Compose template renders and validates", flush=True)
        pika = json.loads(run("docker", "compose", "-f", str(tmp / "pika-cha/compose.yaml"), "config", "--format", "json", capture_output=True).stdout)
        assert set(pika["services"]) == {"server", "client"}
        assert all("ports" not in s for s in pika["services"].values())
        assert pika["services"]["server"]["environment"]["callbackURL"] == "https://pikacha.masings.com/api/users/google/callback"
        conf = tmp / "conf"
        conf.mkdir()
        for source in (ROOT / "infra/proxy/conf.d").glob("*.conf"):
            (conf / source.name).write_text(source.read_text())
        # Match the simple_sites schema without reading state, credentials or private vars.
        sites = re.findall(r'([\w-]+)\s*=\s*\{\s*host\s*=\s*"([^"]+)"\s*upstream\s*=\s*"([^"]+)"\s*\}', tfvars)
        for name, host, upstream in sites:
            (conf / (name + ".conf")).write_text(render((ROOT / "infra/files/site.conf.tftpl").read_text(), {"host": host, "upstream": upstream, "cert_name": "masings-apps"}))
        cert_hosts = sorted(set(host for f in conf.glob("*.conf") for group in re.findall(r"(?m)^\s*server_name\s+([^;]+);", f.read_text()) for host in group.split()))
        assert "pikacha.masings.com" in cert_hosts
        cert_script = render((ROOT / "infra/files/certs.sh.tftpl").read_text(), {"cert_name": "masings-apps", 'join(" ", hosts)': " ".join(cert_hosts), "public_ip": "192.0.2.1", "certbot_email": "fixture@example.invalid"})
        cert_script_path = tmp / "certs.sh"
        cert_script_path.write_text(cert_script)
        run("bash", "-n", str(cert_script_path))
        print("PASS: rendered certs.sh syntax and Pika Cha hostname discovery", flush=True)
        cert = tmp / "cert"
        cert.mkdir()
        run("openssl", "req", "-x509", "-nodes", "-newkey", "rsa:2048", "-days", "1", "-subj", "/CN=pikacha.masings.com", "-keyout", str(cert / "privkey.pem"), "-out", str(cert / "fullchain.pem"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        backend = tmp / "backend.conf"
        backend.write_text('server { listen 3000; location / { return 200 "api:$request_uri"; } }\nserver { listen 8080; location / { return 200 "client:$request_uri"; } }\n')
        token = "pikacha-verify-" + uuid.uuid4().hex[:12]
        network, proxy, upstream = token + "-net", token + "-proxy", token + "-upstream"
        created = []
        try:
            run("docker", "network", "create", network, stdout=subprocess.DEVNULL)
            run("docker", "run", "-d", "--name", upstream, "--network", network, "--network-alias", "pika-cha-server", "--network-alias", "pika-cha-client", "-v", str(backend) + ":/etc/nginx/conf.d/default.conf:ro", IMAGE, stdout=subprocess.DEVNULL)
            created.append(upstream)
            mounts = ["-v", str(conf) + ":/etc/nginx/conf.d:ro", "-v", str(cert) + ":/etc/letsencrypt/live/masings-apps:ro"]
            run("docker", "run", "--rm", *mounts, IMAGE, "nginx", "-t")
            print("PASS: nginx -t with all custom and generated site configs", flush=True)
            run("docker", "run", "-d", "--name", proxy, "--network", network, *mounts, IMAGE, stdout=subprocess.DEVNULL)
            created.append(proxy)
            # BusyBox wget cannot follow 308: inspect the response without following DNS.
            redirect = subprocess.run(["docker", "exec", proxy, "wget", "-SO-", "--no-check-certificate", "--header", "Host: pikacha.masings.com", "https://127.0.0.1/api?x=1"], text=True, capture_output=True)
            assert "308 Permanent Redirect" in redirect.stderr and "Location: https://pikacha.masings.com/api/?x=1" in redirect.stderr, redirect.stderr
            print("PASS: /api?x=1 -> 308 /api/?x=1", flush=True)
            # No host ports; requests originate inside the disposable proxy container.
            for path, expected in [("/api/products/active?name=tea&limit=2", "api:/products/active?name=tea&limit=2"), ("/api/users/google/callback?code=test", "api:/users/google/callback?code=test"), ("/api/", "api:/"), ("/", "client:/"), ("/menu/tea?x=1", "client:/menu/tea?x=1"), ("/apiary", "client:/apiary")]:
                result = run("docker", "exec", proxy, "wget", "-qO-", "--no-check-certificate", "--header", "Host: pikacha.masings.com", "https://127.0.0.1" + path, capture_output=True).stdout
                assert result == expected, (path, result, expected)
                print("PASS: " + path + " -> " + result, flush=True)
        finally:
            for container in reversed(created):
                run("docker", "rm", "-f", container, stdout=subprocess.DEVNULL)
            run("docker", "network", "rm", network, stdout=subprocess.DEVNULL)
        remaining = run("docker", "ps", "-a", "--filter", "name=" + token, "--format", "{{.Names}}", capture_output=True).stdout.strip()
        assert not remaining, remaining
        print("PASS: owned containers/network removed; no production access", flush=True)


if __name__ == "__main__":
    main()
