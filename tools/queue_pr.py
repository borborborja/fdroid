"""Mantiene una única propuesta de catálogo. Este paso solo recibe JSON."""
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from assemble import APPS, EXCLUDED_APPS, WATCH, slot, valid_ref
from review import FIRST_RELEASES, check_debut

BRANCH = "bot/actualizaciones"
FILE = "propuestas.json"
TITLE = "Actualizar las aplicaciones de F-Droid"
OWNER = "borborborja"
REPO = OWNER + "/fdroid"


def validate(plan):
    if not isinstance(plan, dict) or len(plan) > 500:
        raise ValueError("Propuesta incorrecta")
    for key_id, record in plan.items():
        package = record["package"]
        if package in EXCLUDED_APPS:
            raise ValueError(f"Aplicación excluida: {package}")
        if key_id != slot(record):
            raise ValueError("La variante no coincide con su identificador de propuesta")
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*(?:\.[a-zA-Z][a-zA-Z0-9_]*)+", package):
            raise ValueError("Nombre de paquete incorrecto")
        if record["package"] != package or not valid_ref(record["project"], record["tag"], record["asset"]):
            raise ValueError("Referencia de publicación incorrecta")
        for field in ("signer", "sha256"):
            if not re.fullmatch("[a-f0-9]{64}", record[field]):
                raise ValueError("Huella incorrecta")
        if type(record["code"]) is not int or record["code"] <= 0:
            raise ValueError("Código de versión inválido")
        if package in APPS:
            pinned = WATCH[package] if key_id.startswith("wear:") else APPS[package]
            if record["device"] != pinned.get("device", "Móvil"):
                raise ValueError("La propuesta no corresponde al dispositivo registrado")
            if record["project"] != pinned["project"] or record["signer"] != pinned["signer"]:
                raise ValueError(f"Cambio de proyecto o firma en {package}")
        elif package in FIRST_RELEASES or (record["project"] == "fdroid" and record["device"] == "Móvil"):
            check_debut(record)
        for key in ("title", "version", "device", "abi"):
            if not isinstance(record[key], str) or not record[key].isprintable():
                raise ValueError("Texto inesperado en la propuesta")
        if not isinstance(record["sdk"], int):
            raise ValueError("Nivel SDK incorrecto")
        if record.get("icon") and not valid_ref(*record["icon"].split("/")):
            raise ValueError("Ruta de icono incorrecta")


def description(plan):
    lines = ["## Cambios pendientes de firma local", "",
             "Revisa las altas, las versiones y los certificados. Para aprobar y publicar, "
             "ejecuta `./publicar` en tu equipo desde la rama principal. "
             "La siguiente revisión diaria actualizará esta misma PR.", ""]
    for key_id, record in sorted(plan.items()):
        app = record["package"]
        catalog = WATCH if key_id.startswith("wear:") else APPS
        project = record["project"]
        source = f"https://github.com/{OWNER}/{project}"
        tag = record["tag"]
        old = catalog[app]["tag"] if app in catalog else "Alta"
        title = re.sub(r"[^\w .+()-]", "", record["title"])[:68] or app
        lines.extend([f"### {title} · {record['device']} · {old} → {tag}", "",
                      f"[`{record['asset']}`]({source}/releases/tag/{tag}) · "
                      f"[`{app}`]({source}) · código {record['code']}",
                      f"Android API {record['sdk']} o posterior · `{record['abi']}`", ""])
        if app not in APPS:
            if record.get("icon"):
                lines += [f"![Icono de {title}](https://raw.githubusercontent.com/{OWNER}/{project}/{tag}/{record['icon']})", ""]
            summary = re.sub(r"[^\w .,+/()áéíóú-]", "", record["summary"])[:180]
            lines.extend([summary, "", f"Primer certificado del paquete · `{record['signer']}`", ""])
    lines += ["El detalle de los archivos y sus SHA-256 está en `propuestas.json`.",
              "Descarta una propuesta con las opciones de selección del comando local."]
    return "\n".join(lines)


def api(path, method="GET", data=None, missing=False):
    cmd = ["gh", "api", f"repos/{REPO}/{path}", "-X", method]
    if data is not None:
        cmd.extend(["--input", "-"])
    result = subprocess.run(cmd, input=json.dumps(data) if data else None, capture_output=True,
                            timeout=65, text=True)
    if result.returncode:
        if missing and "HTTP 404" in result.stderr:
            return None
        raise RuntimeError(f"{method} {path}: {result.stderr[:250]}")
    return json.loads(result.stdout) if result.stdout else None


def update(plan, base):
    validate(plan)
    if not re.fullmatch("[0-9a-f]{40}", base):
        raise ValueError("Commit de origen inválido")
    if api("branches/main")["commit"]["sha"] != base:
        sys.exit("main ha cambiado durante la revisión. Vuelve a ejecutar el flujo.")
    prs = api(f"pulls?state=open&base=main&head={OWNER}:{BRANCH}")
    if len(prs) > 1:
        sys.exit("Se han encontrado varias PR de la rama reservada.")
    pr = prs[0] if prs else None
    if not plan and not pr:
        print("Catálogo al día. No hace falta una PR.")
        return
    ref = api("git/ref/heads/" + BRANCH, missing=True)
    if not ref:
        if pr:
            sys.exit("La PR no tiene rama actualizable.")
        ref = api("git/refs", "POST", {"ref": "refs/heads/" + BRANCH, "sha": base})
    head = ref["object"]["sha"]
    if pr and head != pr["head"]["sha"]:
        sys.exit("La revisión ha cambiado durante el análisis.")
    if head != base:
        diff = api(f"compare/{base}...{head}")
        if any(f["filename"] != FILE for f in diff["files"]):
            print("Hay trabajo manual o una firma local. Se conserva la rama.")
            return
    current = api(f"contents/{FILE}?ref={head}", missing=True)
    if not plan:
        if current:
            api(f"pulls/{pr['number']}", "PATCH", {"state":"closed"})
            print("La propuesta ya está publicada o ha dejado de estar disponible.")
        return
    content = (json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True)+"\n").encode()
    if not current or base64.b64decode(current["content"]) != content:
        args = dict(message="Reunir las novedades de las apps Android", branch=BRANCH,
                    content=base64.b64encode(content).decode())
        if current:
            args["sha"] = current["sha"]
        api(f"contents/{FILE}", "PUT", args)
    body = description(plan)
    if not pr:
        pr = api("pulls", "POST", dict(title=TITLE, body=body, head=BRANCH, base="main"))
    elif pr["body"] != body:
        api(f"pulls/{pr['number']}", "PATCH", dict(body=body))
    print(pr["html_url"])
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
            print(f"[Revisar la PR conjunta]({pr['html_url']})", file=summary)


if __name__ == "__main__":
    update(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2])
