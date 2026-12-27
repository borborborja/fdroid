"""Pruebas locales. Las llamadas a GitHub y al SDK se sustituyen por datos de ejemplo."""
import base64
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import review
import queue_pr

BASE = "a"*40
HEAD = "b"*40
APP = next(pkg for pkg, app in review.APPS.items() if not app.get("device") and "wear" not in app)
CURRENT = review.APPS[APP]
OLD, = review.CATALOG[APP]["versions"].values()
CODE = OLD["manifest"]["versionCode"]
PLAN = {APP: dict(CURRENT, package=APP, title="Ejemplo", version="2.0", code=CODE+1,
                  tag="v2.0", asset="version-preview.apk", sha256="d"*64, sdk=27,
                  abi="Universal", device="Móvil")}
ASSET = dict(name="version-preview.apk",digest="sha256:"+"d"*64)


class Candidates(unittest.TestCase):
    def examine(self, **overrides):
        details = PLAN[APP] | overrides
        with patch.object(review,"acquire") as download, patch.object(review,"inspect_apk",return_value=details):
            row=review.inspect_asset(CURRENT["project"],"v2.0",ASSET,{APP:CURRENT})
            download.assert_called_once()
            return row

    def test_preview_name_allowed(self):
        self.assertEqual(self.examine()["asset"],ASSET["name"])

    def test_unsigned_or_debug(self):
        with patch.object(review,"subprocess") as cli:
            cli.check_output.side_effect=["Signer #1 certificate SHA-256 digest: "+"a"*64, "application-debuggable"]
            with self.assertRaises(ValueError):
                review.inspect_apk("demo.apk")

    def test_pins_and_version(self):
        for fields in [dict(signer="0"*64),dict(code=CODE),dict(code=CODE-1),
                       dict(device="Wear OS"),dict(package="com.example.changed")]:
            with self.subTest(fields=fields),self.assertRaises(ValueError):
                self.examine(**fields)

    def test_no_download_when_unchanged(self):
        with patch.object(review,"acquire") as download:
            asset=dict(ASSET,digest="sha256:"+CURRENT["sha256"])
            self.assertIsNone(review.inspect_asset(CURRENT["project"],CURRENT["tag"],asset,{APP:CURRENT}))
            download.assert_not_called()

    def test_new_public_project(self):
        candidate = "com.example.new"
        with patch.object(review,"latest",return_value={"tag":"v2.0","assets":[ASSET]}), \
             patch.object(review,"inspect_asset",return_value=dict(PLAN[APP],package=candidate)), \
             patch.object(review,"new_card",return_value={"icon":"app/icon.png"}):
            results, notes=review.inspect("nuevo")
            self.assertEqual(results[0]["package"],candidate)
            self.assertEqual(notes,[])


class Queue(unittest.TestCase):
    def simulate(self, plan, pending=True, manual=False):
        writes=[]
        def fake(path,method="GET",data=None,missing=False):
            if method!="GET":
                writes.append((path,method,data))
                return {"html_url":"https://example.org/1","number":1}
            if path=="branches/main":
                return {"commit":{"sha":BASE}}
            if path.startswith("pulls?"):
                return [{"number":1,"head":{"sha":HEAD},"html_url":"https://example.org/1",
                         "body":queue_pr.description(PLAN)}] if pending else []
            if path.startswith("git/ref/"):
                return {"object":{"sha":HEAD}}
            if path.startswith("compare/"):
                return {"files":[{"filename":"apps.json" if manual else queue_pr.FILE}]}
            if path.startswith("contents/"):
                binary=(json.dumps(PLAN,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()
                return {"content":base64.b64encode(binary).decode(),"sha":HEAD}
            raise AssertionError(path)
        with patch.object(queue_pr,"api",side_effect=fake),contextlib.redirect_stdout(io.StringIO()):
            queue_pr.update(plan,BASE)
        return writes

    def test_no_empty_pr(self):
        self.assertEqual(self.simulate({},pending=False),[])

    def test_idempotent(self):
        self.assertEqual(self.simulate(PLAN),[])

    def test_updated_single_pr(self):
        proposal = {APP:dict(PLAN[APP],tag="v2.1")}
        writes = self.simulate(proposal)
        self.assertEqual([m for _,m,_ in writes],["PUT","PATCH"])
        self.assertEqual(writes[0][2]["sha"],HEAD)
        self.assertEqual(writes[-1][0],"pulls/1")

    def test_signed_branch_untouched(self):
        self.assertEqual(self.simulate({APP:dict(PLAN[APP],tag="v3")},manual=True),[])

    def test_stale(self):
        writes=self.simulate({})
        self.assertEqual(writes,[("pulls/1","PATCH",{"state":"closed"})])

    def test_unexpected_record(self):
        for change in (dict(project="otro"),dict(signer="e"*64),dict(asset="../arbitrario.apk")):
            with self.subTest(change=change),self.assertRaises(ValueError):
                self.simulate({APP:dict(PLAN[APP],**change)})


if __name__=="__main__":
    unittest.main()
