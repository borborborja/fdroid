"""Comprueba los APK originales, firma el catálogo unificado en local y prepara el sitio."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import yaml
from assemble import ROOT, APPS, acquire, apk_name, is_beta, variants, version_by_device
from review import inspect_apk


def check_apk(package, record, apk, previous):
    details = inspect_apk(apk)
    watch = details["device"] == "Wear OS"
    if details["signer"] != record["signer"] or details["package"] != package:
        raise ValueError(f"Firma o identificador incorrecto en {package}")
    if details["device"] != record.get("device", "Móvil"):
        raise ValueError(f"El APK no corresponde al dispositivo esperado en {package}")
    old = version_by_device(previous[package], watch) if package in previous else None
    if old:
        manifest = old["manifest"]
        if manifest["signer"]["sha256"] != [record["signer"]] or details["code"] < manifest["versionCode"]:
            raise ValueError(f"Cambio de certificado o retroceso de versión en {package}")
        if details["code"] == manifest["versionCode"] and record["sha256"] != old["file"]["sha256"]:
            raise ValueError(f"El APK de {details['device']} ha cambiado sin aumentar el código en {package}")
    return details


def prepare_package(base, cache, package, app, previous):
    path = base / "metadata" / (package + ".yml")
    doc = yaml.safe_load(path.read_text())
    if doc["AllowedAPKSigningKeys"] != [app["signer"]]:
        raise ValueError(f"Firma distinta de la permitida en {path.name}")
    builds = []
    for i, record in enumerate(variants(package, app)):
        apk = base / "repo" / "candidate.apk"
        acquire(package, apk, cache, record=record)
        details = check_apk(package, record, apk, previous)
        builds.append(details)
        apk.rename(base / "repo" / apk_name(package, details["code"], i != 0))
    # F-Droid marca como beta todo código superior a CurrentVersionCode.
    # El histórico de cada variante se comprueba por separado en check_apk.
    current = max(builds, key=lambda a: a["code"])
    if is_beta(package, app):
        # Aún no hay una versión estable. En v1, que no tiene canales,
        # identifica la prueba en cada idioma solo en la copia temporal.
        doc.pop("CurrentVersion", None)
        doc["CurrentVersionCode"] = 0
        for summary in (base / "metadata" / package).glob("*/summary.txt"):
            summary.write_text("Beta · " + summary.read_text())
    else:
        doc.update(CurrentVersionCode=current["code"], CurrentVersion=current["version"])
    path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False))


def main():
    if len(sys.argv) != 1:
        sys.exit("Uso: python3 tools/sign.py")
    state = Path.home() / ".local/share/fdroid/borborborja"
    config = state / "config.yml"
    if not config.is_file() or config.stat().st_mode & 0o077:
        sys.exit("Se necesita la configuración de firma privada con permisos 600.")
    cache = state / "cache"
    cache.mkdir(mode=0o700, exist_ok=True)
    published = ROOT / "site/repo/index-v2.json"
    previous = json.loads(published.read_text())["packages"]
    os.umask(0o077)
    with tempfile.TemporaryDirectory(prefix="borja-fdroid-") as name:
        base = Path(name)
        (base / "repo").mkdir()
        shutil.copyfile(published, base / "repo/index-v2.json")
        shutil.copytree(ROOT / "metadata", base / "metadata")
        shutil.copyfile(ROOT / "icon.png", base / "icon.png")
        private = yaml.safe_load(config.read_text())
        public = yaml.safe_load((ROOT / "catalog.yml").read_text())
        if not Path(private["keystore"]).is_file():
            sys.exit("Falta el almacén de firma original.")
        private["sdk_path"] = os.environ["ANDROID_HOME"]
        (base / "config.yml").write_text(yaml.safe_dump(private | public, allow_unicode=True))
        for package, record in APPS.items():
            prepare_package(base, cache, package, record, previous)
        subprocess.run(["fdroid", "update", "--clean"], cwd=base, check=True)
        subprocess.run([sys.executable, ROOT / "tools/package_site.py", base], check=True)
        for path in (base / "metadata").glob("*.yml"):
            shutil.copyfile(path, ROOT / "metadata" / path.name)


if __name__ == "__main__":
    main()
