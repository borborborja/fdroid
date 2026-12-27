"""Las variantes de móvil y reloj se actualizan de forma independiente."""
import unittest
from unittest.mock import patch
import sys
from pathlib import Path
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from assemble import APPS, WATCH, ROOT, slot
import review
import queue_pr


class WatchChannel(unittest.TestCase):
    def setUp(self):
        self.pkg=next(iter(WATCH))
        self.watch=WATCH[self.pkg]
        self.phone=APPS[self.pkg]
        wearable,=review.WATCH_INDEX[self.pkg]["versions"].values()
        mobile,=review.CATALOG[self.pkg]["versions"].values()
        self.latest=dict(package=self.pkg, signer=self.watch["signer"], version="2.0",
                         title="App", sdk=30, abi="Universal", device="Wear OS",
                         code=wearable['manifest']['versionCode']+1)
        self.mobile=dict(self.latest,device="Móvil",code=mobile['manifest']['versionCode']+1)

    def test_artifacts_match_watch_only(self):
        for pkg,pin in WATCH.items():
            entry,=review.WATCH_INDEX[pkg]['versions'].values()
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

    def test_two_different_urls(self):
        def address(base):
            return json.loads((base/'repo/index-v2.json').read_text())['repo']['address']
        url = address(ROOT/'site')
        self.assertEqual(address(ROOT/'site/wear'),url.removesuffix('/repo')+'/wear/repo')
