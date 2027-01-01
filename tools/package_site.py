"""Publica solo índices firmados, recursos referenciados y la página de instalación."""
import hashlib
from html import escape
import json
from pathlib import Path
import shutil
import subprocess
import sys
import re
import ssl
import zipfile

from assemble import ROOT, APPS, sha256, checked_versions, check_v1

site = ROOT / 'site'
site.mkdir(exist_ok=True)
repo = Path(sys.argv[1]).resolve() / 'repo'
entry = json.loads((repo / 'entry.json').read_text())
index = json.loads((repo / 'index-v2.json').read_text())
v1 = json.loads((repo / 'index-v1.json').read_text())
fingerprint = (ROOT / 'fingerprint.txt').read_text().strip()
for jar, name in [('entry.jar','entry.json'), ('index-v1.jar','index-v1.json'), ('index.jar','index.xml')]:
    subprocess.run(['jarsigner','-verify',repo/jar], check=True, stdout=subprocess.DEVNULL)
    cert = subprocess.check_output(['keytool','-printcert','-jarfile',repo/jar,'-rfc'])
    if hashlib.sha256(ssl.PEM_cert_to_DER_cert(re.search("-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", cert.decode(), re.S)[0])).hexdigest().upper() != fingerprint:
        raise ValueError(f'Firma inesperada en {jar}')
    with zipfile.ZipFile(repo/jar) as archive:
        if archive.read(name) != (repo/name).read_bytes():
            raise ValueError(f'Contenido distinto en {name}')
if index["repo"]["address"] != "https://borborborja.github.io/fdroid/repo":
    raise ValueError("Dirección del repositorio incorrecta")
if set(index["packages"]) != set(APPS) or set(v1["packages"]) != set(APPS):
    raise ValueError("Faltan aplicaciones")
files = {'entry.jar','entry.json','index-v1.jar','index-v1.json','index.jar','index.xml'}
def check_file(info):
    filename = info['name'].removeprefix('/')
    target = (repo/filename).resolve()
    if not target.is_relative_to(repo) or sha256(target) != info['sha256']:
        raise ValueError(filename)
    if not filename.endswith('.apk'):
        files.add(filename)
    return filename
check_file(entry['index'])
for diff in entry.get('diffs',{}).values():
    check_file(diff)
check_file(index['repo']['icon']['en-US'])
cards=[]
for package, app in index['packages'].items():
    meta = app['metadata']
    info = APPS[package]
    versions = checked_versions(package, info, app)
    check_v1(package, v1["packages"], versions)
    for _, version in versions:
        check_file(version["file"])
    icon=check_file(meta['icon']['en-US'])
    url='https://github.com/borborborja/'+info['project']
    title=meta['name']['en-US']
    summary=meta['summary'].get('es-ES') or meta['summary']['en-US']
    secondary = f'<a href="{escape(url)}">Código</a>' if meta.get("sourceCode") else ""
    downloads = ""
    if len(versions) == 2:
        subtitle = "Móvil y Wear OS"
        links = []
        for record, version in versions:
            device = record.get("device", "Móvil")
            name = escape(version["manifest"]["versionName"])
            path = escape(version["file"]["name"])
            links.append(f'<a href="repo{path}" download aria-label="Descargar {escape(title)} para {device} {name}">'
                         f'{device} ↓<small>v{name}</small></a>')
        downloads = '<div class="downloads">' + "".join(links) + '</div>'
        # Un proyecto compartido puede alojar versiones de varias aplicaciones.
        if info["project"] == "fdroid" and info["tag"] == info["wear"]["tag"]:
            primary = f'<a href="{escape(url)}/releases/tag/{escape(info["tag"])}">Ver versión ↗</a>'
        else:
            primary = f'<a href="{escape(url)}/releases">Ver versiones ↗</a>'
    else:
        subtitle = "v" + escape(versions[0][1]["manifest"]["versionName"])
        primary = f'<a href="{escape(url)}/releases/tag/{escape(info["tag"])}">Ver versión ↗</a>'
        if versions[0][1].get("releaseChannels") == ["Beta"]:
            path = escape(versions[0][1]["file"]["name"])
            primary = f'<a href="repo{path}" download aria-label="Descargar la beta de {escape(title)}">Descargar beta ↓</a>'
        elif not secondary:
            path = escape(versions[0][1]["file"]["name"])
            secondary = f'<a href="repo{path}" download aria-label="Descargar APK de {escape(title)}">Descargar APK ↓</a>'
    cards.append((title.casefold(),f'''<li id="{escape(package)}">
<article><img src="repo/{escape(icon)}" width="54" height="54" alt=""><div><h3>{escape(title)}</h3><small>{subtitle}</small></div></article>
<p>{escape(summary)}</p>
{downloads}<div class="meta">{primary}{secondary}</div>
</li>'''))
out=site/'repo'
if out.exists():
    shutil.rmtree(out)
for name in files:
    (out/name).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(repo/name,out/name)
html=(ROOT/'tools/home.html').read_text().replace('@@CARDS@@','\n'.join(c for _,c in sorted(cards)))
share=index['repo']['address'].removeprefix('https://')+'?fingerprint='+fingerprint
(site/'index.html').write_text(html.replace('@@TOTAL@@',str(len(cards))).replace('@@SHARE@@',share).replace('@@FINGERPRINT@@',fingerprint))
(out/'index.html').write_text('''<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0;url=../">
<title>Borja · Apps</title><a href="../">Añadir el catálogo a F-Droid</a></html>''')
shutil.copyfile(ROOT/'icon.png',site/'icon.png')
subprocess.run(['qrencode','-l','M','-s','10','-m','4','-o',site/'qr.png','https://'+share],check=True)
print(len(cards),'aplicaciones verificadas')
