"""Compara el catálogo con las versiones estables públicas. Solo lectura."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

from assemble import APPS


def discover(owner="borborborja"):
    """Busca también proyectos públicos que aún no tienen ficha en apps.json."""
    known = {app["project"].casefold() for app in APPS.values()}
    names = subprocess.check_output(
        ["gh", "api", "--paginate", f"users/{owner}/repos?type=owner&per_page=100",
         "--jq", ".[] | select(.private == false) | .name"],
        text=True, timeout=60
    )
    return sorted(name for name in names.splitlines() if name.casefold() not in known)


def candidate(project):
    result = subprocess.run(
        ["gh", "api", f"repos/borborborja/{project}/releases/latest",
         "--jq", "{tag_name, assets: [.assets[] | select(.name | ascii_downcase | endswith(\".apk\")) | {name, digest}]}"],
        capture_output=True, text=True, timeout=40
    )
    if result.returncode:
        if "HTTP 404" in result.stderr:
            return None
        return f"{project} · error consultando la publicación"
    release = json.loads(result.stdout)
    if not release["assets"]:
        return None
    lines = [f"{project} · sin ficha · revisar {release['tag_name']}"]
    for asset in release["assets"]:
        lines.append(f"  {asset['name']}  {asset['digest']}")
    return "\n".join(lines)


def inspect(item):
    package, pinned=item
    project=pinned["project"]
    response = subprocess.run(
        ["gh", "api", f"repos/borborborja/{project}/releases/latest",
         "--jq", "{tag_name, assets: [.assets[] | select(.name | endswith(\".apk\")) | {name, digest}]}"],
        capture_output=True, text=True, timeout=40
    )
    if response.returncode:
        return f"{project} · error consultando la publicación"
    release=json.loads(response.stdout)
    if release['tag_name']==pinned['tag'] and any(
        asset['name']==pinned['asset'] and asset['digest']=='sha256:'+pinned['sha256']
        for asset in release['assets']
    ):
        return f"{project} · {pinned['tag']} al día"
    printout=[f"{project} · revisar {pinned['tag']} → {release['tag_name']}"]
    for asset in release['assets']:
        printout.append(f"  {asset['name']}  {asset['digest']}")
    return '\n'.join(printout)

if __name__=='__main__':
    with ThreadPoolExecutor(4) as pool:
        for report in pool.map(inspect,sorted(APPS.items())):
            print(report)
        for report in pool.map(candidate, discover()):
            if report:
                print(report)
