"""Compara el catálogo con las versiones estables públicas. Solo lectura."""
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

from assemble import APPS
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
