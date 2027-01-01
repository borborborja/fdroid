"""Revisión diaria de versiones estables públicas. Los APK se inspeccionan sin ejecutarlos."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from assemble import APPS, EXCLUDED_APPS, ROOT, WATCH, acquire, slot, valid_ref, version_by_device

OWNER = "borborborja"
CATALOG = json.loads((ROOT / "site/repo/index-v2.json").read_text())["packages"]


# El catálogo también distribuye APK de proyectos privados. Un alta desde
# esa publicación compartida requiere una revisión previa de los bytes exactos.
# Una vez incorporada a APPS se usa exclusivamente el historial firmado.
FIRST_RELEASES = {
    "news.facet.app": dict(
        project="fdroid", tag="facet-news-v1.0.0", asset="facet-news-1.0.0.apk",
        version="1.0.0", code=7, device="Móvil", sdk=26,
        signer="e6c6a804d49f144321a3c4a682f5f555bade2a7d86a3af33dc4b51ba27f1ab0f",
        sha256="83a2fde7f57dcf37dfeb12f5a1c8d746fdf24140287914eefb1f642bbdd28241",
    ),
}


def check_debut(item):
    expected = FIRST_RELEASES.get(item["package"])
    if not expected or any(item.get(k) != v for k, v in expected.items()):
        raise ValueError("el APK no coincide con el alta revisada")


def api(endpoint, query, extra=()):
    proc = subprocess.run(["gh", "api", *extra, endpoint, "--jq", query],
                          text=True, capture_output=True, timeout=100)
    if proc.returncode:
        if "/releases/latest" in endpoint and "HTTP 404" in proc.stderr:
            return []
        raise RuntimeError(f"No se pudo consultar {endpoint}")
    return [json.loads(line) for line in proc.stdout.splitlines() if line]


def projects():
    names = api(f"users/{OWNER}/repos?type=owner&per_page=100",
                '.[] | select(.private == false) | .name | @json', ['--paginate'])
    return sorted(set(names))


def latest(project):
    rows = api(f"repos/{OWNER}/{project}/releases/latest",
               'select(.draft == false and .prerelease == false) | '
               '{tag: .tag_name, assets: [.assets[] | select(.name | ascii_downcase | '
               'endswith(".apk")) | {name, digest}]} | @json')
    return rows[0] if rows else None


def inspect_apk(path):
    def run(*cmd):
        return subprocess.check_output([*cmd, path], text=True, timeout=100,
                                       stderr=subprocess.DEVNULL, env={k: v for k,v in os.environ.items() if k not in {"GH_TOKEN","GITHUB_TOKEN"}})

    cert = run("apksigner", "verify", "--print-certs")
    keys = re.findall(r"certificate SHA-256 digest: ([0-9a-f]{64})", cert)
    if len(keys) != 1 or "CN=Android Debug" in cert:
        raise ValueError("certificado de depuración o firma múltiple")
    info = run("aapt", "dump", "badging")
    identity = re.search(r"^package: name='([\w.]+)' versionCode='(\d+)' versionName='([^']+)'", info, re.M)
    if not identity or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+", identity[1]):
        raise ValueError("identificador de paquete o versión inválidos")
    if "application-debuggable" in info or identity[1].endswith(".debug"):
        raise ValueError("depuración activada")
    device = "Móvil"
    if "android.hardware.type.watch" in info:
        device = "Wear OS"
    elif "leanback-launchable-activity:" in info or "android.hardware.type.television" in info:
        device = "Android TV"
    label = re.search(r"^application-label:'(.+)'$", info, re.M)
    sdk = re.search(r"^sdkVersion:'(\d+)'", info, re.M)
    abi = re.search(r"^native-code:(.+)$", info, re.M)
    return dict(device=device, package=identity[1], code=int(identity[2]), version=identity[3],
                title=label[1] if label else identity[1], signer=keys[0],
                sdk=int(sdk[1]) if sdk else 1, abi=abi[1].replace("'", "").strip() if abi else "Universal")


def inspect_asset(project, tag, asset, known):
    name = asset["name"]
    digest = asset.get("digest") or ""
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError("falta el SHA-256 de GitHub")
    if not valid_ref(project, tag, name):
        raise ValueError("referencia incompatible")
    for record in known.values():
        if record["sha256"] == digest[7:]:
            return None
    for watch in WATCH.values():
        if watch["project"] == project and watch["sha256"] == digest[7:]:
            return None
    with tempfile.TemporaryDirectory() as folder:
        apk = Path(folder) / "app.apk"
        record = dict(project=project, tag=tag, asset=name, sha256=digest[7:])
        acquire(project, apk, record=record)
        details = inspect_apk(apk)
    app = details["package"]
    if app in EXCLUDED_APPS:
        raise ValueError("aplicación excluida por el propietario")
    if app in APPS:
        pinned = WATCH[app] if slot(details).startswith("wear:") else APPS[app]
        if app not in known or project != pinned["project"]:
            raise ValueError("identificador ya asignado a otro proyecto")
        if details["device"] != pinned.get("device", "Móvil"):
            raise ValueError(f"{details['device']} comparte identificador con otra variante")
        old = version_by_device(CATALOG[app], details["device"] == "Wear OS")
        if not old:
            raise ValueError("falta la variante anterior en el índice")
        if (details["signer"] != pinned["signer"] or pinned["signer"] != APPS[app]["signer"]
                or [details["signer"]] != old["manifest"]["signer"]["sha256"]):
            raise ValueError("cambio de certificado")
        if old["file"]["sha256"] != pinned["sha256"]:
            raise ValueError("la variante anterior no coincide con el registro")
        if details["code"] <= old["manifest"]["versionCode"]:
            raise ValueError("el código de versión no ha aumentado")
    elif app in FIRST_RELEASES:
        check_debut(details | record)
    elif known and (details["device"] == "Móvil" or details["signer"] not in {a["signer"] for a in known.values()}):
        raise ValueError("paquete distinto del registrado")
    return details | record


def new_card(project, tag, device):
    repo, = api(f"repos/{OWNER}/{project}", "{description, license: .license.spdx_id} | @json")
    paths = api(f"repos/{OWNER}/{project}/git/trees/{tag}?recursive=1",
                '.tree[] | select(.type == "blob") | .path | select(endswith("/icon.png") or endswith("/ic_launcher-playstore.png")) | @json')
    variant = {"Wear OS":"wear","Android TV":"tv","Móvil":"phone"}[device]
    icons = [path for path in paths if "/"+variant+"/" in "/"+path]
    options = icons or [p for p in paths if "/tv/" not in p and "/wear/" not in p]
    icon = next((p for p in sorted(options) if all(valid_ref(x) for x in p.split("/"))), "")
    return dict(icon=icon, summary=(repo["description"] or project)[:180],
                license=repo["license"] or "Unknown")


def inspect(project):
    release = latest(project)
    if not release or not release["assets"]:
        return [], []
    registered = {pkg: rec for pkg, rec in APPS.items() if rec["project"] == project}
    candidates = {}
    notes = []
    for asset in release["assets"]:
        try:
            proposal = inspect_asset(project, release["tag"], asset, registered)
        except (ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
            reason = str(error) if isinstance(error, ValueError) else "falló la descarga o verificación"
            notes.append(f"{project} · {asset['name']} · {reason}")
            continue
        if proposal:
            candidates.setdefault(slot(proposal), []).append(proposal)
    updates = []
    for pkg, variants in candidates.items():
        pinned = WATCH.get(pkg[5:]) if pkg.startswith("wear:") else registered.get(pkg)
        if len(variants) > 1 and pinned:
            selected = [a for a in variants if a["asset"] == pinned["asset"]]
            if selected:
                variants = selected
        if len(variants) != 1:
            notes.append(f"{project} · varias variantes para {pkg}, revisar manualmente")
        else:
            item = variants[0]
            if item["package"] not in APPS:
                if item["package"] in FIRST_RELEASES:
                    folder = Path("metadata") / item["package"]
                    summary = (ROOT / folder / "es-ES/summary.txt").read_text().strip()
                    item.update(icon=str(folder / "en-US/icon.png"), summary=summary, license="Unknown")
                else:
                    item.update(new_card(project, item["tag"], item["device"]))
            updates.append(item)
    return updates, notes


def scan():
    updates, notes = [], []
    names = projects()
    if not names:
        raise RuntimeError("GitHub devolvió una lista de repositorios vacía")
    for record in APPS.values():
        if record["project"] not in names:
            notes.append(f"{record['project']} · proyecto fuera de la lista pública, se conserva la versión previa")
    with ThreadPoolExecutor(4) as pool:
        for changes, messages in pool.map(inspect, names):
            updates.extend(changes)
            notes.extend(messages)
    proposals = {}
    for item in updates:
        if slot(item) in proposals:
            raise ValueError("Dos proyectos proponen el mismo identificador")
        proposals[slot(item)] = item
    print(f"{len(names)} repositorios públicos revisados. {len(proposals)} propuestas.")
    for item in updates:
        print(item["project"], item["tag"], item["asset"])
    for message in notes:
        print(message)
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as out:
            print(f"## {len(names)} repositorios públicos · {len(proposals)} propuestas", file=out)
            for item in updates:
                print("-", item["package"], item["tag"], file=out)
            for message in notes:
                print("    " + " ".join(message.split()), file=out)
    return proposals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    proposals = scan()
    if args.out:
        args.out.write_text(json.dumps(proposals, ensure_ascii=False, indent=2, sort_keys=True)+"\n")
