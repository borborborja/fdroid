"""Verifica el aislamiento del ensayo sin acceder a GitHub ni a la clave privada."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import publish


class LocalCheckout(unittest.TestCase):
    def test_first_apk_keeps_reviewed_listing(self):
        pkg = "org.example.scanner"
        sha = "a" * 64
        signer = "b" * 64
        item = dict(package=pkg, project="fdroid", asset="scanner.apk", tag="scanner-v1",
                    code=1, device="Móvil", sha256=sha, signer=signer)
        version = dict(file=dict(name=f"/{pkg}_1.apk", sha256=sha),
                       manifest=dict(versionCode=1, signer=dict(sha256=[signer])))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            ficha = folder / "metadata" / (pkg + ".yml")
            ficha.parent.mkdir()
            content = f"Name: Scanner\nCategories: [Graphics]\nAllowedAPKSigningKeys: [{signer}]\n"
            ficha.write_text(content)
            index = folder / "site/repo/index-v2.json"
            index.parent.mkdir(parents=True)
            index.write_text(json.dumps({"packages": {pkg: {"versions": {sha: version}}}}))
            with patch.object(Path, "home", return_value=folder), \
                 patch.object(publish, "acquire", side_effect=lambda p, apk, record: apk.touch()), \
                 patch.object(publish, "inspect_apk", return_value={"signer": signer}), \
                 patch.object(publish, "render_icon") as icon, \
                 patch.object(publish.subprocess, "run") as run:
                publish.prepare(folder, {pkg: item})
                run.assert_called_once_with([sys.executable, "tools/sign.py"], cwd=folder, check=True)
                icon.assert_not_called()
            self.assertEqual(ficha.read_text(), content)
            self.assertEqual(json.loads((folder / "apps.json").read_text())[pkg]["signer"], signer)

    def test_isolated_git(self):
        env = dict(os.environ, GIT_ALLOW_PROTOCOL='file', GIT_CONFIG_NOSYSTEM='1',
                   GIT_CONFIG_GLOBAL=os.devnull)
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ,env,clear=True):
            testdir = Path(tmp).resolve()
            mirror = testdir/'remoto.git'
            local = testdir/'prueba'
            subprocess.run(['git','init','-q','--bare','-b','main',mirror],check=True)
            subprocess.run(['git','init','-q','-b','main',local],check=True)
            with patch.object(publish,'ROOT',local):
                self.assertEqual(publish.git('rev-parse','--show-toplevel'),str(local))
                publish.git('remote','add','origin',str(mirror))
                self.assertEqual(publish.git('remote','get-url','--push','origin'),str(mirror))
                tree=publish.git('write-tree')
                commit=publish.git('-c','user.name=Prueba','-c','user.email=test@example.invalid',
                                   'commit-tree',tree,'-m','Prueba sin red')
                publish.git('push','-q','origin',commit+':refs/heads/ensayo')
                self.assertEqual(publish.git('rev-parse','refs/heads/ensayo',cwd=mirror),commit)
