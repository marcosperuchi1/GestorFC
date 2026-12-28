"""Offline publication regression: no production credentials, network or writes."""
import io
import json
import os
import sys
import tempfile
import types
import unittest
import urllib.parse
from pathlib import Path
from unittest.mock import patch

import publish_verified_18421 as p


class FakeClientError(Exception):
    def __init__(self, code):
        self.response = {"Error": {"Code": code}}
        super().__init__(code)


class ReleaseStorage:
    def __init__(self, initial_version):
        self.key = "updates/latest.json"
        self.objects = {self.key: json.dumps({"version": initial_version}).encode()}
        self.events = []

    def get_object(self, Bucket, Key):
        self.events.append(("origin-read", Key))
        if Key not in self.objects:
            raise FakeClientError("NoSuchKey")
        data = self.objects[Key]
        return {"Body": io.BytesIO(data), "ETag": '"' + str(hash(data)) + '"'}

    def upload_file(self, filename, bucket, key, ExtraArgs):
        self.events.append(("asset-write", key))
        if key in self.objects:
            raise AssertionError("Immutable object overwrite")
        self.objects[key] = Path(filename).read_bytes()

    def put_object(self, Bucket, Key, Body, **kwargs):
        self.events.append(("manifest-write", Key))
        self.objects[Key] = Body

    def public_open(self, url):
        key = urllib.parse.urlsplit(url).path.lstrip("/")
        self.events.append(("public-read", key))
        return io.BytesIO(self.objects[key])


class PublisherTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.out = self.root / "artifacts"
        self.out.mkdir()
        self.exe = self.out / p.EXE
        self.exe.write_bytes(b"MZ-offline-regression-placeholder")
        self.sig = self.out / (p.EXE + ".sig")
        self.sig.write_bytes(b"offline-regression-signature\n")
        self.manifest = json.dumps({
            "version": p.VERSION,
            "notes": "offline test",
            "platforms": {"windows-x86_64": {
                "signature": self.sig.read_text().strip(),
                "url": p.BASE + p.EXE,
            }},
        }).encode()
        (self.out / "latest.json").write_bytes(self.manifest)
        p.write_json(self.out / "candidate-provenance-18421.json", {
            "ok": True, "version": p.VERSION, "candidateRun": "test-run",
            "candidateCommit": "test-commit", "sourceSha256": "test-source",
            "installerSha256": p.sha_file(self.exe),
            "installerBytes": self.exe.stat().st_size,
        })
        self.predecessor = ".".join(map(str, p.MIN_PREDECESSOR))
        self.storage = ReleaseStorage(self.predecessor)

    def publish(self):
        # These stand-ins are EXCLUSIVELY for exercising the publisher logic
        # without production access. Real signature and source validation
        # remain mandatory in the actual Windows workflow.
        boto = types.ModuleType("boto3")
        boto.client = lambda *args, **kwargs: self.storage
        botocore = types.ModuleType("botocore")
        exceptions = types.ModuleType("botocore.exceptions")
        exceptions.ClientError = FakeClientError
        botocore.exceptions = exceptions
        env = {"GITHUB_RUN_ID": "test-run", "GITHUB_SHA": "test-commit",
            "R2_ACCOUNT_ID": "test", "R2_BUCKET": "test",
            "R2_ACCESS_KEY_ID": "test", "R2_SECRET_ACCESS_KEY": "test"}
        with patch.dict(os.environ, env), patch.dict(sys.modules, {
            "boto3": boto, "botocore": botocore, "botocore.exceptions": exceptions
        }), patch.object(p, "verify_candidate_reports", return_value="test-source"), \
            patch.object(p.subprocess, "run") as signer, \
            patch.object(p, "public_open", self.storage.public_open):
            p.publish(self.root, self.root / "mock-public-key")
            signer.assert_called_once()

    def writes(self):
        return [event for event in self.storage.events if event[0].endswith("-write")]

    def test_release_identity(self):
        self.assertEqual(p.VERSION, "18.421.0")
        self.assertEqual(p.TARGET, p.version_of(self.manifest))
        self.assertEqual(p.MIN_PREDECESSOR, (18, 420, 0))

    def test_promote_predecessor_then_idempotent_retry(self):
        self.publish()
        self.assertEqual(self.storage.objects[self.storage.key], self.manifest)
        self.assertEqual(self.writes(), [
            ("asset-write", "updates/" + p.EXE),
            ("asset-write", "updates/" + p.EXE + ".sig"),
            ("manifest-write", self.storage.key),
        ])
        switch = self.storage.events.index(("manifest-write", self.storage.key))
        for asset in (p.EXE, p.EXE + ".sig"):
            self.assertIn(("public-read", "updates/" + asset), self.storage.events[:switch])
            self.assertIn(("public-read", "updates/" + asset), self.storage.events[switch+1:])
        receipt = p.read_json(self.out / p.REPORT)
        self.assertTrue(receipt["publicManifestExact"])
        self.assertFalse(receipt["alreadyPublishedIdentically"])
        self.storage.events.clear()
        self.publish()
        self.assertEqual(self.writes(), [])
        self.assertTrue(p.read_json(self.out / p.REPORT)["alreadyPublishedIdentically"])

    def test_reject_older_unapproved_release(self):
        self.storage.objects[self.storage.key] = json.dumps({"version": "18.414.0"}).encode()
        with self.assertRaisesRegex(RuntimeError, "approved predecessor or target"):
            self.publish()
        self.assertEqual(self.writes(), [])

    def test_reject_newer_release(self):
        newer = (p.TARGET[0], p.TARGET[1] + 1, 0)
        self.storage.objects[self.storage.key] = json.dumps({"version": ".".join(map(str, newer))}).encode()
        with self.assertRaisesRegex(RuntimeError, "approved predecessor or target"):
            self.publish()
        self.assertEqual(self.writes(), [])

    def test_reject_conflicting_target(self):
        self.storage.objects[self.storage.key] = json.dumps({"version": p.VERSION, "notes": "different"}).encode()
        with self.assertRaisesRegex(RuntimeError, "already exists with different metadata"):
            self.publish()
        self.assertEqual(self.writes(), [])

    def test_reject_conflicting_immutable_installer(self):
        self.storage.objects["updates/" + p.EXE] = b"not the signed candidate"
        old_feed = self.storage.objects[self.storage.key]
        with self.assertRaisesRegex(RuntimeError, "Immutable R2 object differs"):
            self.publish()
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.storage.objects[self.storage.key], old_feed)


if __name__ == "__main__":
    unittest.main(verbosity=2)

