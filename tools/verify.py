"""Comprueba los dos formatos del catálogo público y descarga cada APK e icono."""
from concurrent.futures import ThreadPoolExecutor
import hashlib

import requests
import yaml
from fdroidserver import common, index

from assemble import ROOT, APPS, checked_versions, check_v1


def verify():
    url = yaml.safe_load((ROOT / "catalog.yml").read_text())["repo_url"]
    link = url + "?fingerprint=" + (ROOT / "fingerprint.txt").read_text().strip()
    common.config = common.read_config()
    v2, _ = index.download_repo_index_v2(link)
    v1, _ = index.download_repo_index_v1(link)
    if v2["repo"]["address"] != url or v1["repo"]["address"] != url:
        raise ValueError("Dirección de catálogo incorrecta")
    if set(v2["packages"]) != set(APPS) or set(APPS) != {app["packageName"] for app in v1["apps"]}:
        raise ValueError("Aplicaciones distintas en los índices publicados")
    print("Firmas de los índices v1 y v2 verificadas.")

    def check_file(file):
        with requests.get(url + file["name"], stream=True, timeout=60) as response:
            response.raise_for_status()
            sha = hashlib.sha256()
            for chunk in response.iter_content(2**18):
                sha.update(chunk)
            if sha.hexdigest() != file["sha256"]:
                raise ValueError(f"Archivo incorrecto en {file['name']}")

    def check(package):
        item = v2["packages"][package]
        versions = checked_versions(package, APPS[package], item)
        check_v1(package, v1["packages"], versions)
        check_file(item["metadata"]["icon"]["en-US"])
        for record, version in versions:
            check_file(version["file"])
            print(f"{package} · {record.get('device', 'Móvil')} · {record['tag']} OK", flush=True)
        return len(versions)

    with ThreadPoolExecutor(4) as pool:
        total = sum(pool.map(check, APPS))
    print(f"{len(APPS)} fichas y {total} APK verificados.")


if __name__ == "__main__":
    verify()
