"""Revisa las firmas de los APK, firma el catálogo en local y prepara el sitio."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import yaml
from assemble import ROOT, APPS, acquire

state=Path.home()/'.local/share/fdroid/borborborja'
config=state/'config.yml'
if not config.is_file() or config.stat().st_mode & 0o077:
    sys.exit('Se necesita la configuración de firma privada con permisos 600.')
cache=state/'cache'
cache.mkdir(mode=0o700,exist_ok=True)
published=ROOT/'site/repo/index-v2.json'
previous=json.loads(published.read_text())['packages'] if published.exists() else {}
os.umask(0o077)
with tempfile.TemporaryDirectory(prefix='borja-fdroid-') as name:
    base=Path(name)
    (base/'repo').mkdir()
    if published.exists():
        shutil.copyfile(published,base/'repo/index-v2.json')
    shutil.copytree(ROOT/'metadata',base/'metadata')
    shutil.copyfile(ROOT/'icon.png',base/'icon.png')
    private=yaml.safe_load(config.read_text())
    public=yaml.safe_load((ROOT/'catalog.yml').read_text())
    if not Path(private['keystore']).is_file():
        sys.exit('Falta el almacén de firma original.')
    private['sdk_path']=os.environ['ANDROID_HOME']
    (base/'config.yml').write_text(yaml.safe_dump(private|public,allow_unicode=True))
    for app,record in APPS.items():
        apk=base/'repo'/(app+'.apk')
        acquire(app,apk,cache)
        cert=subprocess.check_output(['apksigner','verify','--print-certs',apk],text=True)
        digests=re.findall('certificate SHA-256 digest: ([0-9a-f]{64})',cert)
        if digests!=[record['signer']]:
            sys.exit(f'Firma de APK inesperada en {app}')
        badging=subprocess.check_output(['aapt','dump','badging',apk],text=True)
        match=re.search(r"package: name='([^']+)' versionCode='([0-9]+)' versionName='([^']+)'",badging)
        if 'application-debuggable' in badging or not match or match[1]!=app:
            sys.exit(f'APK de depuración o identificador incorrecto en {app}')
        if app in previous:
            prev,=previous[app]['versions'].values()
            old=prev['manifest']
            if old['signer']['sha256']!=digests or int(match[2])<old['versionCode']:
                sys.exit(f'Cambio de certificado o retroceso de versión en {app}')
            if int(match[2])==old['versionCode'] and record['sha256']!=prev['file']['sha256']:
                sys.exit(f'El APK ha cambiado sin aumentar el código de versión en {app}')
        path=base/'metadata'/(app+'.yml')
        doc=yaml.safe_load(path.read_text())
        if doc['AllowedAPKSigningKeys']!=digests:
            sys.exit(f'Firma distinta de la permitida en {path.name}')
        doc.update(CurrentVersionCode=int(match[2]),CurrentVersion=match[3])
        path.write_text(yaml.safe_dump(doc,allow_unicode=True,sort_keys=False))
        apk.rename(base/'repo'/f"{app}_{match[2]}.apk")
    subprocess.run(['fdroid','update','--clean'],cwd=base,check=True)
    subprocess.run([sys.executable,ROOT/'tools/package_site.py',base],check=True)
    for path in (base/'metadata').glob('*.yml'):
        shutil.copyfile(path,ROOT/'metadata'/path.name)
