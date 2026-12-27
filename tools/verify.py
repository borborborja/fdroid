"""Verifica los índices remotos con F-Droid y comprueba los APK publicados."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import requests
import yaml
from fdroidserver import common, index

from assemble import ROOT, APPS, WATCH

def verify(catalog, apps):
    url = yaml.safe_load((catalog).read_text())['repo_url']
    link = url+'?fingerprint='+(ROOT/'fingerprint.txt').read_text().strip()
    common.config = common.read_config()
    v2, _ = index.download_repo_index_v2(link)
    v1, _ = index.download_repo_index_v1(link)
    if set(v2['packages']) != set(apps) or set(apps) != {app['packageName'] for app in v1['apps']}:
        raise ValueError('Aplicaciones distintas en los índices publicados')
    print('Firmas de los índices v1 y v2 verificadas.')

    def check(app):
        item = v2['packages'][app]
        version, = item['versions'].values()
        if version['file']['sha256'] != apps[app]['sha256']:
            raise ValueError(f'Versión diferente en {app}')
        for file in (item['metadata']['icon']['en-US'], version['file']):
            with requests.get(url+file['name'], stream=True, timeout=60) as response:
                response.raise_for_status()
                sha = hashlib.sha256()
                for chunk in response.iter_content(2**18):
                    sha.update(chunk)
                if sha.hexdigest() != file['sha256']:
                    raise ValueError(f'Archivo incorrecto en {app}')
        print(f'{app} OK', flush=True)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(check, apps))

verify(ROOT/'catalog.yml',APPS)
verify(ROOT/'wear/catalog.yml',WATCH)
