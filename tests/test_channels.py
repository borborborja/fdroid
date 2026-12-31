"""El permiso para distribuir Mica Pocket no se hereda al cambiar de APK."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from assemble import APPS, ROOT, checked_versions, is_beta


class ReleaseChannels(unittest.TestCase):
    def test_only_approved_apk_is_beta(self):
        digest = "3f679a70c6f5fe69e25cc64be4f2b20002176b9933fc81305d924d55786536ca"
        for pkg, sha, beta in (("cat.micaos.android", digest, True),
                               ("cat.micaos.android", "a" * 64, False),
                               ("cat.micaos.android", "f74411e39c418c4dcef54060a52358c3bc2fea132fe945906283df972084fb76", False),
                               ("cat.micaos.android", "e33afdd301282bad88e8b6f28185c0dfa10ddbfd386c9a21217b0f456dec6e49", False),
                               ("cat.micaos.android", "96375d15038dde8d7efd7f1bd6f81ffa3c4abee11aaedaa67e74d5dd0ed047d4", False),
                               ("cat.micaos.android", "c704b137e77a1db47923202921581a4d6911540dd50a167b0ef938fff6ea1d35", False),
                               ("cat.micaos.android", "0a35c68c2c69abe15fb1d88439771c5e1ae454330ae6cc92cbbfd7de013bbd89", False),
                               ("cat.micaos.android", "dd584c3ca082f3a93e885ba66831199d068d1ee52fa1bb1b197da713c6b24224", False),
                               ("cat.micaos.android", "117b96ba696a41680eea73d7974df7082f518bc511e3a550869cdca221a7ef9c", False),
                               ("cat.micaos.android", "4e5b03a972c10fc5608a24678f7d999e8ca5fffb556cdbd7248baec4af4ac2a2", False),
                               ("cat.micaos.android", "a80c81240c7f47f2bbebc18bc93e2375f140dd3187072575c648d6d2210fee98", False),
                               ("cat.micaos.android", "083ec8880c3c8e6768be2f3d3bdcec52bd59aa762e8d47dc8f2e57cbba5ceb9b", False),
                               ("cat.micaos.android", "7c1f318405a15e73bb7fc2b7bd765d76674c45d28df0c599acbbd8fed695f3f1", False),
                               ("cat.micaos.android", "dfdc30c649f4a1b1c1e159f0c92ccb0e2c91e91394aec6690f8b7ad1da9d1d92", False),
                               ("cat.micaos.android", "c5e28e28240951861ed31549d4aca7ceaf6f7b093f721ccfbdd5b78910752301", False),
                               ("cat.micaos.android", "f2f155ef4e62f1b450f0525e0b50b63dba8d5f4478d31f04e7304da09c429871", False),
                               ("cat.micaos.android", "7ff431f88deff190faf6948108bb0e3983c8b805de30724cb67b7e0f32a20cec", False),
                               ("cat.micaos.android", "838c892202b86e58381818ed70a27440041e96f6ef02617fef1e44d18a143f4c", False),
                               ("cat.micaos.pocket", digest, False),
                               ("cat.micaos.android", "650844edecbc41022753e43496cd938e6ab95419b9975ef1eeb9b50e6e9dbf66", False),
                               ("cat.micaos.android", "dfdc885728c64fe7fb8a4a4754964d32383cc3de21ed3108cdc723671fb717ab", False),
                               ("cat.micaos.android", "041485fd7061e0545c0d6f7b7480f24ab658d2b286e1146383ac8c582a276167", False),
                               ("cat.micaos.android", "b86c930ac03fee448a9ffa2ff52f047f97ff2589eac1bd2fef2ef9798ab57971", False),
                               ("cat.micaos.android", "80ec63ddd9e64c98359390020ebb3e6e7b6ffc2e5704d3470ae459ae49aeffc6", False),
                               ("org.example.other", digest, False)):
            app = dict(sha256=sha, signer="b" * 64)
            version = dict(file=dict(name=f"/{pkg}_33.apk", sha256=sha),
                           manifest=dict(versionCode=33, signer=dict(sha256=[app["signer"]])))
            entry = {"versions": {sha: version}}
            for channels in ([], ["Beta"], ["Beta", "Nightly"]):
                with self.subTest(package=pkg, sha=sha, channels=channels):
                    version["releaseChannels"] = channels
                    if channels == (["Beta"] if beta else []):
                        self.assertEqual(checked_versions(pkg, app, entry), [(app, version)])
                    else:
                        with self.assertRaises(ValueError):
                            checked_versions(pkg, app, entry)

    def test_single_pocket_listing(self):
        pocket = [pkg for pkg, app in APPS.items() if app["project"] == "micaOS"]
        self.assertEqual(pocket, ["cat.micaos.android"])
        for name in ("index-v1.json", "index-v2.json"):
            index = json.loads((ROOT / "site/repo" / name).read_text())
            self.assertNotIn("cat.micaos.pocket", index["packages"])
            self.assertIn(pocket[0], index["packages"])

    def test_stable_pocket_is_the_recommended_update(self):
        pkg = "cat.micaos.android"
        record = APPS[pkg]
        if is_beta(pkg, record):
            self.skipTest("La única ficha todavía ofrece la beta autorizada")
        repo = ROOT / "site/repo"
        v1 = json.loads((repo / "index-v1.json").read_text())
        v2 = json.loads((repo / "index-v2.json").read_text())["packages"][pkg]
        listing = next(a for a in v1["apps"] if a["packageName"] == pkg)
        (_, version), = checked_versions(pkg, record, v2)
        manifest = version["manifest"]
        self.assertGreater(manifest["versionCode"], 36)
        self.assertEqual(int(listing["suggestedVersionCode"]), manifest["versionCode"])
        self.assertEqual(listing["suggestedVersionName"], manifest["versionName"])
        self.assertFalse(version.get("releaseChannels"))
        for locale in ("ca", "es-ES", "en-US"):
            summary = v2["metadata"]["summary"][locale]
            self.assertFalse(summary.startswith("Beta · "))
            self.assertEqual(listing["localized"][locale]["summary"], summary)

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
