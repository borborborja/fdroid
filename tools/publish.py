"""Publica una propuesta aprobada utilizando el firmante local y los flujos de Pages."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time


from assemble import ROOT, APPS, WATCH, acquire, valid_ref, checked_versions
from queue_pr import BRANCH, FILE, OWNER, REPO, api, validate
from review import inspect_apk


def run(*cmd, cwd=None):
    return subprocess.check_output(cmd, cwd=ROOT if cwd is None else cwd, text=True).strip()


def git(*args, cwd=None):
    return run("git", "-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential",
               *args, cwd=cwd)


def render_icon(folder, item, path):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    icon = item.get("icon")
    if not icon:
        shutil.copyfile(ROOT / "icon.png", path)
        return
    if not valid_ref(*icon.split("/")):
        sys.exit("Ruta de icono incorrecta")
    source = f"https://raw.githubusercontent.com/{OWNER}/{item['project']}/{item['tag']}/{icon}"
    tmp = folder / "launcher.png"
    subprocess.run(["curl", "-fsSL", "--proto", "=https", "--proto-redir", "=https",
                    "--max-filesize", "5000000", "--retry", "2", "--max-time", "50",
                    source, "-o", tmp], check=True)
    with Image.open(tmp, formats=["PNG"]) as image:
        if max(image.size) > 4096:
            raise ValueError("Icono demasiado grande")
        image.convert("RGBA").resize((192,192), Image.Resampling.LANCZOS).save(path)


def apply_plan(plan):
    """Preserva la otra variante, incluso si se proponen ambas en la misma PR."""
    catalog = APPS.copy()
    for key, item in plan.items():
        pkg = item["package"]
        record = {k: item[k] for k in ("project", "tag", "asset", "sha256", "signer")}
        if item["device"] != "Móvil":
            record["device"] = item["device"]
        if key.startswith("wear:"):
            catalog[pkg] = catalog[pkg] | {"wear": record}
        else:
            if "wear" in catalog.get(pkg, {}):
                record["wear"] = catalog[pkg]["wear"]
            catalog[pkg] = record
    return catalog


def prepare(folder, plan):
    catalog = apply_plan(plan)
    for item in plan.values():
        pkg = item["package"]
        apk = folder / "candidate.apk"
        acquire(pkg, apk, record=item)
        actual = inspect_apk(apk)
        if any(item.get(k) != v for k,v in actual.items()):
            sys.exit(f"Los datos descargados difieren de la PR en {pkg}")
        # Una ficha revisada en main puede preceder al primer APK público.
        # sign.prepare_package comprueba su certificado antes de firmar.
        ficha = folder / "metadata" / (pkg+".yml")
        if pkg not in APPS and not ficha.is_file():
            import yaml
            url = f"https://github.com/{OWNER}/{item['project']}"
            summary = " ".join(item["summary"].split())[:160]
            title = item["title"]
            if item["device"] != "Móvil":
                title += " · " + item["device"]
            doc = dict(Categories=["System"], License=item["license"], SourceCode=url,
                       IssueTracker=url+"/issues", Changelog=url+"/releases", Name=title,
                       Summary=summary, Description=summary, CurrentVersion=item["version"],
                       CurrentVersionCode=item["code"], AllowedAPKSigningKeys=[item["signer"]])
            ficha.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False))
            render_icon(folder, item, folder/"metadata"/pkg/"en-US/icon.png")
        cache = Path.home()/".local/share/fdroid"/OWNER/"cache"
        cache.mkdir(mode=0o700,parents=True,exist_ok=True)
        shutil.copyfile(apk,cache/item["sha256"])
        apk.unlink()
    (folder/"apps.json").write_text(json.dumps(catalog,indent=2,sort_keys=True)+"\n")
    if catalog != APPS:
        subprocess.run([sys.executable,"tools/sign.py"], cwd=folder, check=True)
    packages = json.loads((folder/"site/repo/index-v2.json").read_text())["packages"]
    for key, item in plan.items():
        pkg = item["package"]
        versions = checked_versions(pkg, catalog[pkg], packages[pkg])
        _, version = versions[1 if key.startswith("wear:") else 0]
        if version["file"]["sha256"] != item["sha256"] or version["manifest"]["versionCode"] != item["code"]:
            raise ValueError(f"El índice generado difiere para {pkg}")


def wait_pages(commit):
    for _ in range(80):
        result = api(f"actions/workflows/pages.yml/runs?head_sha={commit}&event=push")
        runs = result["workflow_runs"]
        if runs:
            job = runs[0]
            if job["status"] == "completed":
                if job["conclusion"] != "success":
                    sys.exit("El catálogo está fusionado. Revisa Pages en "+job["html_url"])
                print("Pages ha terminado.",job["html_url"], flush=True)
                # GitHub Pages puede conservar una copia anterior unos minutos.
                for delay in (0, 20, 45, 55):
                    if delay:
                        time.sleep(delay)
                    if subprocess.run([sys.executable,"tools/verify.py"],cwd=ROOT).returncode == 0:
                        print("Catálogo publicado y verificado.")
                        return
                sys.exit("Repite ./publicar --verificar para comprobar la caché de Pages.")
        time.sleep(10)
    sys.exit("Tiempo agotado esperando a Pages. Comprueba ./publicar --verificar.")


def confirm(plan):
    for pkg, item in plan.items():
        source = WATCH if pkg.startswith("wear:") else APPS
        before = source.get(item["package"], {}).get("tag", "ALTA")
        print(f"{before} → {item['tag']}  {pkg}  {item['device']}")
        print(f"  {item['project']} · {item['asset']} · código {item['code']}")
        if item["package"] not in APPS:
            print("  Nuevo certificado",item["signer"])
    print("Se aprobarán estas aplicaciones, se firmará el índice y se fusionará la PR.")
    if input("Escribe PUBLICAR para continuar: ").strip() != "PUBLICAR":
        sys.exit("Cancelado antes de firmar.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--ensayo",action="store_true",help="Revisa y firma una copia temporal sin subir nada")
    mode.add_argument("--verificar",action="store_true",help="Verifica las descargas y las firmas públicas")
    parser.add_argument("--omitir",action="append",default=[],metavar="PAQUETE")
    opts = parser.parse_args()
    if opts.verificar:
        subprocess.run([sys.executable,"tools/verify.py"],check=True,cwd=ROOT)
        return
    if os.environ.get("GITHUB_ACTIONS"):
        sys.exit("El catálogo se firma en el equipo local.")
    if git("status","--porcelain") or git("branch","--show-current")!="main":
        sys.exit("Usa una copia limpia de main. Conserva tus cambios locales antes de continuar.")
    remote = git("remote", "get-url", "--push", "origin").removesuffix(".git")
    if remote not in {f"https://github.com/{REPO}", f"git@github.com:{REPO}", f"ssh://git@github.com/{REPO}"}:
        sys.exit("El remoto de publicación no coincide con el catálogo.")
    git("fetch","origin","main")
    base = git("rev-parse","origin/main")
    if git("rev-parse","HEAD")!=base:
        sys.exit("Actualiza primero main con git pull --ff-only.")
    prs=api(f"pulls?state=open&base=main&head={OWNER}:{BRANCH}")
    if not prs:
        print("No hay una propuesta pendiente.")
        return
    pr,=prs
    head = pr["head"]["sha"]
    if pr["head"]["repo"]["full_name"] != REPO or pr["draft"]:
        sys.exit("Se necesita una PR abierta de la rama reservada del catálogo.")
    git("fetch","origin",BRANCH)
    if git("rev-parse","FETCH_HEAD") != head:
        sys.exit("La PR ha cambiado. Repite la revisión.")
    if git("diff","--name-only",base+"..."+head) != FILE:
        sys.exit("La PR contiene cambios manuales o ya firmados. Revisa la diferencia en GitHub.")
    plan=json.loads(git("show",head+":"+FILE))
    validate(plan)
    for pkg in opts.omitir:
        if pkg not in plan:
            sys.exit(f"Paquete desconocido en la PR: {pkg}")
        del plan[pkg]
    if not plan:
        sys.exit("No hay aplicaciones seleccionadas.")
    print(pr["html_url"])
    if not opts.ensayo:
        confirm(plan)
    with tempfile.TemporaryDirectory(prefix="fdroid-publicar-") as temp:
        folder=Path(temp)/"catalogo"
        git("worktree","add","--quiet","--detach",str(folder),base)
        try:
            prepare(folder,plan)
            git("add","--","metadata","apps.json","site",cwd=folder)
            print(git("diff","--cached","--stat",cwd=folder))
            if opts.ensayo:
                print("Ensayo correcto. La copia temporal se descarta.")
                return
            if api("branches/main")["commit"]["sha"]!=base or api(f"pulls/{pr['number']}")["head"]["sha"]!=head:
                sys.exit("La PR o main han cambiado. Repite la revisión.")
            # Conserva la historia de la PR. El árbol final procede de main y los archivos firmados.
            tree=git("write-tree",cwd=folder)
            args=["commit-tree",tree,"-p",head]
            if not subprocess.run(["git","merge-base","--is-ancestor",base,head],cwd=ROOT).returncode==0:
                args.extend(["-p",base])
            signed=git(*args,"-m",f"Firmar la actualización de {len(plan)} aplicaciones",cwd=folder)
            git("push","origin",f"{signed}:refs/heads/{BRANCH}")
            # GitHub recalcula la posibilidad de fusión al recibir el índice firmado.
            for delay in (1, 2, 3, 5, 8, 13):
                time.sleep(delay)
                state = api(f"pulls/{pr['number']}")
                if state["base"]["sha"] != base or state["head"]["sha"] != signed:
                    sys.exit("La PR o main han cambiado después de la firma. Revisa la diferencia.")
                if state["mergeable"] is not None:
                    break
            if not state["mergeable"]:
                sys.exit("La PR ha quedado firmada. Comprueba los conflictos en GitHub.")
            merge=api(f"pulls/{pr['number']}/merge","PUT",dict(sha=signed,merge_method="merge",
                      commit_title=f"Publicar {len(plan)} cambios en F-Droid (#{pr['number']})"))
            if not merge.get("merged"):
                sys.exit("La PR ha quedado firmada. Comprueba su estado en GitHub.")
        finally:
            git("worktree","remove","--force",str(folder))
    git("pull","--ff-only","origin","main")
    wait_pages(merge["sha"])


if __name__=="__main__":
    main()
