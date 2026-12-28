"""El permiso para distribuir la RC15 no se hereda al cambiar de APK."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from assemble import APPS, ROOT, checked_versions, is_beta


class ReleaseChannels(unittest.TestCase):
    def test_only_approved_apk_is_beta(self):
        digest = "80ec63ddd9e64c98359390020ebb3e6e7b6ffc2e5704d3470ae459ae49aeffc6"
        for pkg, sha, beta in (("cat.micaos.pocket", digest, True),
                               ("cat.micaos.pocket", "a" * 64, False),
                               ("org.example.other", digest, False)):
            app = dict(sha256=sha, signer="b" * 64)
            version = dict(file=dict(name=f"/{pkg}_15.apk", sha256=sha),
                           manifest=dict(versionCode=15, signer=dict(sha256=[app["signer"]])))
            entry = {"versions": {sha: version}}
            for channels in ([], ["Beta"], ["Beta", "Nightly"]):
                with self.subTest(package=pkg, sha=sha, channels=channels):
                    version["releaseChannels"] = channels
                    if channels == (["Beta"] if beta else []):
                        self.assertEqual(checked_versions(pkg, app, entry), [(app, version)])
                    else:
                        with self.assertRaises(ValueError):
                            checked_versions(pkg, app, entry)

    def test_beta_listing_in_both_indexes_and_website(self):
        repo = ROOT / "site/repo"
        v1 = json.loads((repo / "index-v1.json").read_text())
        v2 = json.loads((repo / "index-v2.json").read_text())
        for pkg, app in APPS.items():
            if not is_beta(pkg, app):
                continue
            listing = next(a for a in v1["apps"] if a["packageName"] == pkg)
            self.assertFalse(listing.get("suggestedVersionName"))
            self.assertEqual(int(listing.get("suggestedVersionCode", 0)), 0)
            info = v2["packages"][pkg]
            for locale in ("ca", "es-ES", "en-US"):
                summary = info["metadata"]["summary"][locale]
                self.assertTrue(summary.startswith("Beta · "))
                self.assertEqual(listing["localized"][locale]["summary"], summary)
            (_, version), = checked_versions(pkg, app, info)
            page = (ROOT / "site/index.html").read_text()
            self.assertIn('href="repo' + version["file"]["name"] + '" download', page)
