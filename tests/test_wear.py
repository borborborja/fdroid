"""Las variantes de móvil y reloj se actualizan de forma independiente."""
import unittest
from unittest.mock import patch
import sys
from pathlib import Path
import json
from copy import deepcopy
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from assemble import APPS, WATCH, ROOT, slot, checked_versions, version_by_device, assemble, check_v1
import publish
import review
import queue_pr


class WatchChannel(unittest.TestCase):
    def setUp(self):
        self.pkg=next(iter(WATCH))
        self.watch=WATCH[self.pkg]
        self.phone=APPS[self.pkg]
        wearable=version_by_device(review.CATALOG[self.pkg],True)
        mobile=version_by_device(review.CATALOG[self.pkg],False)
        self.latest=dict(package=self.pkg, signer=self.watch["signer"], version="2.0",
                         title="App", sdk=30, abi="Universal", device="Wear OS",
                         code=wearable['manifest']['versionCode']+1)
        self.mobile=dict(self.latest,device="Móvil",code=mobile['manifest']['versionCode']+1)

    def test_artifacts_match_watch_only(self):
        for pkg,pin in WATCH.items():
            entry=version_by_device(review.CATALOG[pkg],True)
            self.assertIn({'name':'android.hardware.type.watch'},entry['manifest']['features'])
            self.assertEqual(APPS[pkg]['signer'],pin['signer'])
            self.assertEqual(entry['manifest']['signer']['sha256'],[pin['signer']])
            self.assertEqual(entry['file']['sha256'],pin['sha256'])
            self.assertNotEqual(APPS[pkg]['sha256'],pin['sha256'])

    def test_same_id_and_version(self):
        same=dict(self.latest,code=self.mobile['code'])
        self.assertNotEqual(slot(same),slot(self.mobile))
        self.assertEqual(same['package'],self.mobile['package'])

    def test_one_pr_for_two_variants(self):
        release=dict(tag="v2.0",assets=[dict(name="phone.apk",digest="sha256:"+"a"*64),
                                      dict(name="wear.apk",digest="sha256:"+"f"*64)])
        with patch.object(review,"latest",return_value=release),patch.object(review,"acquire"), \
             patch.object(review,"inspect_apk",side_effect=[self.mobile,self.latest]):
            changes,notes=review.inspect(self.phone["project"])
        self.assertEqual(notes,[])
        self.assertEqual(len(changes),2)
        plan={slot(row):row for row in changes}
        queue_pr.validate(plan)
        self.assertEqual(set(plan),{self.pkg,'wear:'+self.pkg})
        self.assertIn('Wear OS',queue_pr.description(plan))
        with self.assertRaises(ValueError):
            queue_pr.validate({self.pkg:plan['wear:'+self.pkg]})

    def test_watch_rollback_or_new_signer(self):
        for variant in (dict(self.latest,signer='0'*64),dict(self.latest,code=self.latest['code']-1)):
            with patch.object(review,'acquire'),patch.object(review,'inspect_apk',return_value=variant),self.assertRaises(ValueError):
                review.inspect_asset(self.phone['project'],'v2',dict(name='watch.apk',digest='sha256:'+'1'*64),
                                     {self.pkg:self.phone})

    def test_one_url_both_formats_and_all_devices(self):
        root = ROOT / "site/repo"
        v1 = json.loads((root / "index-v1.json").read_text())
        v2 = json.loads((root / "index-v2.json").read_text())
        for index in (v1, v2):
            self.assertEqual(index["repo"]["address"], "https://borborborja.github.io/fdroid/repo")
            self.assertEqual(set(index["packages"]), set(APPS))
        for pkg, app in APPS.items():
            builds = checked_versions(pkg, app, v2["packages"][pkg])
            self.assertEqual(len(builds), 2 if pkg in WATCH else 1)
            check_v1(pkg, v1["packages"], builds)
        self.assertNotIn("org.fweardroid.wear", WATCH)
        self.assertEqual(slot(dict(package="org.fweardroid.wear",device="Wear OS")), "org.fweardroid.wear")

    def test_only_the_main_catalog_is_published(self):
        indexes = list((ROOT / "site").rglob("entry.jar"))
        self.assertEqual(indexes, [ROOT / "site/repo/entry.jar"])
        self.assertEqual(list((ROOT / "site").rglob("qr.png")), [ROOT / "site/qr.png"])
        page = (ROOT / "site/index.html").read_text()
        self.assertNotIn('href="./wear/', page)
        for pkg in WATCH:
            for _, version in checked_versions(pkg, APPS[pkg], review.CATALOG[pkg]):
                self.assertIn('href="repo' + version["file"]["name"] + '"', page)

    def test_update_one_or_both_in_either_order(self):
        old = deepcopy(APPS[self.pkg])
        wear = dict(self.watch, package=self.pkg, sha256="a"*64, device="Wear OS")
        phone = dict(self.phone, package=self.pkg, sha256="b"*64, device="Móvil")
        for records in ((wear,), (phone,), (phone,wear), (wear,phone)):
            plan = {slot(row): row for row in records}
            new = publish.apply_plan(plan)[self.pkg]
            self.assertEqual(new["sha256"], phone["sha256"] if phone in records else old["sha256"])
            self.assertEqual(new["wear"]["sha256"], wear["sha256"] if wear in records else old["wear"]["sha256"])
            self.assertEqual(APPS[self.pkg], old)

    def test_two_apks_even_with_same_code_and_reversed_order(self):
        entry = deepcopy(review.CATALOG[self.pkg])
        mobile = version_by_device(entry,False)
        watch = version_by_device(entry,True)
        code = mobile["manifest"]["versionCode"]
        watch["manifest"]["versionCode"] = code
        watch["file"]["name"] = f"/{self.pkg}_{code}_wear.apk"
        for _ in range(2):
            versions = checked_versions(self.pkg, self.phone, entry)
            self.assertEqual([x[1] for x in versions], [mobile,watch])
            entry["versions"] = dict(reversed(entry["versions"].items()))

    def test_swapped_apk_missing_variant_tampering_and_beta(self):
        for change in ("missing","device","filename","hash","signer","beta"):
            entry = deepcopy(review.CATALOG[self.pkg])
            watch = version_by_device(entry,True)
            if change == "missing":
                del entry["versions"][self.watch["sha256"]]
            elif change == "device":
                watch["manifest"]["features"] = []
            elif change == "filename":
                watch["file"]["name"] = version_by_device(entry,False)["file"]["name"]
            elif change == "hash":
                watch["file"]["sha256"] = self.phone["sha256"]
            elif change == "signer":
                watch["manifest"]["signer"]["sha256"] = ["0"*64]
            else:
                watch["releaseChannels"] = ["Beta"]
            with self.subTest(change=change), self.assertRaises(ValueError):
                checked_versions(self.pkg, self.phone, entry)

    def test_page_build_downloads_both_apks(self):
        with TemporaryDirectory() as temp, patch("assemble.acquire") as acquire:
            root = Path(temp)
            (root/"repo").mkdir()
            data = {"packages":{self.pkg:review.CATALOG[self.pkg]}}
            (root/"repo/index-v2.json").write_text(json.dumps(data))
            assemble(root, {self.pkg:self.phone})
            self.assertEqual({c.kwargs["record"]["sha256"] for c in acquire.call_args_list},
                             {self.watch["sha256"], self.phone["sha256"]})
            self.assertEqual(len({c.args[1] for c in acquire.call_args_list}), 2)

    def test_version_below_watch_still_updates_phone(self):
        # Rumb usa un rango de códigos mucho más alto en el reloj.
        if self.mobile["code"] >= self.latest["code"]:
            self.skipTest("El paquete de prueba no usa rangos separados")
        with patch.object(review,"acquire"), patch.object(review,"inspect_apk",return_value=self.mobile):
            result = review.inspect_asset(self.phone["project"],"v2",
                                          dict(name="mobile.apk",digest="sha256:"+"f"*64),
                                          {self.pkg:self.phone})
        self.assertEqual(result["code"],self.mobile["code"])
