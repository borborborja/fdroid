"""Reúne los APK originales en un directorio ya provisto de índices firmados."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
APPS = json.loads((ROOT / "apps.json").read_text())


WATCH = json.loads((ROOT / "wear/apps.json").read_text())


def slot(record):
    """Clave de propuesta separada del identificador Android real."""
    pkg = record["package"]
    return "wear:" + pkg if record["device"] == "Wear OS" and pkg in WATCH else pkg


def sha256(file):
    with file.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def valid_ref(*parts):
    return all(isinstance(part, str) and re.fullmatch(r"[a-zA-Z0-9._+-]+", part)
               and part not in {".", ".."} for part in parts)


def acquire(package, target, cache=None, record=None):
    app = record if record is not None else APPS[package]
    repo, tag, asset = (app[key] for key in ("project", "tag", "asset"))
    if not valid_ref(repo, tag, asset) or not re.fullmatch(r"[0-9a-f]{64}", app["sha256"]):
        raise ValueError(f"Referencia inválida para {package}")
    url = f"https://github.com/borborborja/{repo}/releases/download/{quote(tag)}/{quote(asset)}"
    source = cache / app["sha256"] if cache else None
    if not source or not source.exists():
        tmp = (source or target).with_suffix(".part")
        subprocess.run(["curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                        "--retry", "3", "--max-time", "240", url, "-o", str(tmp)], check=True)
        if sha256(tmp) != app["sha256"]:
            raise ValueError(f"SHA-256 incorrecto en {package}")
        tmp.replace(source or target)
    if source:
        import shutil
        shutil.copyfile(source, target)
    if sha256(target) != app["sha256"]:
        raise ValueError(f"Descarga alterada para {package}")
    print(f"{package}  {tag}  OK", flush=True)


def assemble(folder, apps=APPS):
    repo = folder / "repo"
    index = json.loads((repo / "index-v2.json").read_text())
    if set(index["packages"]) != set(apps):
        raise ValueError("Firma de nuevo el catálogo tras cambiar apps.json")

    def get_apk(package):
        versions = index["packages"][package]["versions"]
        if len(versions) != 1:
            raise ValueError(f"Se esperaba una versión de {package}")
        version = next(iter(versions.values()))
        file = version["file"]
        if file["sha256"] != apps[package]["sha256"]:
            raise ValueError(f"El índice y el manifiesto difieren en {package}")
        if apps[package]["signer"] not in version["manifest"]["signer"]["sha256"]:
            raise ValueError(f"Certificado diferente en {package}")
        path = file["name"]
        if not re.fullmatch("/" + re.escape(package) + r"_[0-9]+\.apk", path):
            raise ValueError(f"Nombre de APK inválido en {package}")
        acquire(package, repo / path[1:], record=apps[package])

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get_apk, apps))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    site = parser.parse_args().site
    assemble(site)
    assemble(site / "wear", WATCH)
