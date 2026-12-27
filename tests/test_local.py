"""Verifica el aislamiento del ensayo sin acceder a GitHub ni a la clave privada."""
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
