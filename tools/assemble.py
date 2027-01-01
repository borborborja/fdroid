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
EXCLUDED_APPS = frozenset(json.loads((ROOT / "excluded-apps.json").read_text()))
if EXCLUDED_APPS.intersection(APPS):
    raise ValueError("Hay aplicaciones excluidas en el catálogo")
WATCH = {pkg: app["wear"] for pkg, app in APPS.items() if "wear" in app}


def is_beta(package, record):
    """Excepción manual para el APK de Mica Pocket 0.9.0-rc15.20, sin ampliar la revisión diaria."""
    return (package == "cat.micaos.android"
            and record["sha256"] == "3f679a70c6f5fe69e25cc64be4f2b20002176b9933fc81305d924d55786536ca")


def slot(record):
    """Clave de propuesta separada del identificador Android real."""
    pkg = record["package"]
    return "wear:" + pkg if record["device"] == "Wear OS" and pkg in WATCH else pkg


def variants(package, app):
    """Un APK principal y, solo si comparte paquete, otro para el reloj."""
    if "wear" not in app:
        return (app,)
    watch = app["wear"]
    if (app.get("device", "Móvil") != "Móvil" or watch.get("device") != "Wear OS"
            or watch["project"] != app["project"] or watch["signer"] != app["signer"]
            or watch["sha256"] == app["sha256"]):
        raise ValueError(f"Variante de reloj incorrecta en {package}")
    return app, watch


def apk_name(package, code, secondary):
    # Dos APK de la misma versión pueden compartir incluso el versionCode (Haul).
    if not valid_ref(package) or type(code) is not int or code <= 0:
        raise ValueError(f"Nombre o código incorrecto en {package}")
    suffix = "_wear" if secondary else ""
    return f"{package}_{code}{suffix}.apk"


def version_by_device(entry, watch):
    """Identifica la variante por las funciones requeridas, sin depender del orden."""
    matches = []
    for version in entry["versions"].values():
        features = version["manifest"].get("features", [])
        required = any(f["name"] == "android.hardware.type.watch" and f.get("required", True)
                       for f in features)
        if required == watch:
            matches.append(version)
    if len(matches) > 1:
        raise ValueError("Hay más de una versión para el mismo dispositivo")
    return matches[0] if matches else None


def checked_versions(package, app, entry):
    """Devuelve las versiones aprobadas en orden principal, reloj."""
    records = variants(package, app)
    if len(entry["versions"]) != len(records):
        raise ValueError(f"Faltan o sobran variantes de {package}")
    result = []
    for i, record in enumerate(records):
        version = version_by_device(entry, record.get("device") == "Wear OS")
        expected = ["Beta"] if is_beta(package, record) else []
        if not version or version.get("releaseChannels", []) != expected:
            raise ValueError(f"Falta la versión de {package} en el canal aprobado")
        file, manifest = version["file"], version["manifest"]
        if manifest["signer"]["sha256"] != [record["signer"]]:
            raise ValueError(f"Certificado diferente en {package}")
        if file["sha256"] != record["sha256"] or entry["versions"].get(file["sha256"]) != version:
            raise ValueError(f"El índice y el manifiesto difieren en {package}")
        if file["name"] != "/" + apk_name(package, manifest["versionCode"], i != 0):
            raise ValueError(f"Nombre de APK inválido en {package}")
        result.append((record, version))
    return result


def check_v1(package, packages, checked):
    """Los dos formatos deben ofrecer los mismos APK y requisitos de reloj."""
    versions = packages[package]
    if len(versions) != len(checked):
        raise ValueError(f"Número de APK incorrecto en el índice v1 de {package}")
    by_name = {v["apkName"]: v for v in versions}
    for record, version in checked:
        old = by_name.get(version["file"]["name"][1:])
        if (not old or old["hash"] != record["sha256"] or old["signer"] != record["signer"]
                or old["versionCode"] != version["manifest"]["versionCode"]
                or ("android.hardware.type.watch" in old.get("features", []))
                != (record.get("device") == "Wear OS")):
            raise ValueError(f"El índice v1 difiere del v2 en {package}")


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
        for record, version in checked_versions(package, apps[package], index["packages"][package]):
            acquire(package, repo / version["file"]["name"][1:], record=record)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(get_apk, apps))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    site = parser.parse_args().site
    assemble(site)
