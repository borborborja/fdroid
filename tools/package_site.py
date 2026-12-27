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

from assemble import ROOT, APPS, WATCH, sha256

wear = sys.argv[2:] == ["--wear"]
apps = WATCH if wear else APPS
site = ROOT / 'site/wear' if wear else ROOT / 'site'
site.mkdir(exist_ok=True)
repo = Path(sys.argv[1]).resolve() / 'repo'
entry = json.loads((repo / 'entry.json').read_text())
index = json.loads((repo / 'index-v2.json').read_text())
fingerprint = (ROOT / 'fingerprint.txt').read_text().strip()
for jar, name in [('entry.jar','entry.json'), ('index-v1.jar','index-v1.json'), ('index.jar','index.xml')]:
    subprocess.run(['jarsigner','-verify',repo/jar], check=True, stdout=subprocess.DEVNULL)
    cert = subprocess.check_output(['keytool','-printcert','-jarfile',repo/jar,'-rfc'])
    if hashlib.sha256(ssl.PEM_cert_to_DER_cert(re.search("-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", cert.decode(), re.S)[0])).hexdigest().upper() != fingerprint:
        raise ValueError(f'Firma inesperada en {jar}')
    with zipfile.ZipFile(repo/jar) as archive:
        if archive.read(name) != (repo/name).read_bytes():
            raise ValueError(f'Contenido distinto en {name}')
if index["repo"]["address"] != "https://borborborja.github.io/fdroid/" + ("wear/repo" if wear else "repo"):
    raise ValueError("Dirección del repositorio incorrecta")
if set(index["packages"]) != set(apps):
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
    info = apps[package]
    version, = app['versions'].values()
    manifest = version['manifest']
    check_file(version['file'])
    if version['file']['sha256'] != info['sha256'] or manifest['signer']['sha256'] != [info['signer']]:
        raise ValueError(f'Verifica el certificado y SHA-256 de {package}')
    icon=check_file(meta['icon']['en-US'])
    url='https://github.com/borborborja/'+info['project']
    title=meta['name']['en-US']
    summary=meta['summary']['en-US']
    release=escape(url+'/releases/tag/'+info['tag'])
    if wear:
        artifact = url+'/releases/download/'+info['tag']+'/'+info['asset']
        primary = f'<a href="{escape(artifact)}">Descargar APK del reloj ↓</a>'
    else:
        primary = f'<a href="{release}">Ver versión ↗</a>'
    cards.append((title.casefold(),f'''<li>
<article><img src="repo/{escape(icon)}" width="54" height="54" alt=""><div><h3>{escape(title)}</h3><small>v{escape(manifest['versionName'])}</small></div></article>
<p>{escape(summary)}</p>
<div class="meta">{primary}<a href="{escape(url)}">Código</a></div>
</li>'''))
out=site/'repo'
if out.exists():
    shutil.rmtree(out)
for name in files:
    (out/name).parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(repo/name,out/name)
html=(ROOT/'tools/home.html').read_text().replace('@@CARDS@@','\n'.join(c for _,c in sorted(cards)))
if wear:
    html=html.replace("Mis apps para Android","Apps para Wear OS")
    html=html.replace("<title>Borja · Apps para F-Droid</title>","<title>Borja · Wear OS</title>")
    start=html.index('<p>Abre este enlace')
    end=html.index('<div class="actions">',start)
    html=html[:start]+"""<p>Añade esta fuente en un cliente compatible con Wear OS o descarga el APK de cada ficha para instalarlo en el reloj. Para el teléfono, usa el <a href="../" style="color:#76e9ce;text-decoration:underline">catálogo de móvil</a>.</p>"""+html[end:]
    html=re.sub('<p class="watch-link">.*?</p>', '',html)
    for resource in ('style.css','catalog.js'):
        shutil.copyfile(ROOT/'site'/resource,site/resource)
share=index['repo']['address'].removeprefix('https://')+'?fingerprint='+fingerprint
(site/'index.html').write_text(html.replace('@@TOTAL@@',str(len(cards))).replace('@@SHARE@@',share).replace('@@FINGERPRINT@@',fingerprint))
(out/'index.html').write_text('''<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0;url=../">
<title>Borja · Apps</title><a href="../">Añadir el catálogo a F-Droid</a></html>''')
shutil.copyfile(ROOT/'icon.png',site/'icon.png')
subprocess.run(['qrencode','-l','M','-s','10','-m','4','-o',site/'qr.png','https://'+share],check=True)
print(len(cards),'aplicaciones verificadas')
