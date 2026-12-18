"""Offline concurrency, storage failure and configuration contract tests."""

import io
import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from function import func
from test_alert import fire, reset


class Storage:
    def __init__(self):
        self.items = {}
        self.reject = False

    def get_object(self, ns, bucket, key):
        if key not in self.items:
            raise func.oci.exceptions.ServiceError(404, "ObjectNotFound", {}, "missing")
        version, data = self.items[key]
        return SimpleNamespace(
            headers={"etag": version}, data=SimpleNamespace(content=data)
        )

    def put_object(self, ns, bucket, key, data, **kw):
        version = self.items.get(key, (None,))[0]
        if not key.startswith("preview/") and (
            self.reject
            or kw.get("if_match") != version
            or (version is None and kw.get("if_none_match") != "*")
        ):
            raise func.oci.exceptions.ServiceError(
                412, "PreconditionFailed", {}, "conflict"
            )
        version = str(int(version or 0) + 1)
        self.items[key] = (version, data)
        return SimpleNamespace(headers={"etag": version})


class Delivery(unittest.TestCase):
    def setUp(self):
        env = dict(
            ALARM_ID="demo",
            STATE_NAMESPACE="demo",
            STATE_BUCKET="bucket",
            FROM_EMAIL="a@example.org",
            TO_EMAIL="b@example.org",
            SENDER_COMPARTMENT="demo",
            PILOT_PREVIEW="0",
        )
        self.enterContext(patch.dict(os.environ, env, clear=True))
        self.enterContext(
            patch.object(func.oci.auth.signers, "get_resource_principals_signer")
        )
        self.store = Storage()
        self.enterContext(
            patch.object(
                func.oci.object_storage, "ObjectStorageClient", return_value=self.store
            )
        )
        self.send = self.enterContext(
            patch.object(func, "EmailDPClient")
        ).return_value.submit_email

    def invoke(self, event=fire):
        return func.handler(None, io.BytesIO(json.dumps(event).encode()))

    def test_conflict_prevents_submission(self):
        self.store.reject = True
        with self.assertRaises(func.oci.exceptions.ServiceError):
            self.invoke()
        self.send.assert_not_called()

    def test_overlapping_invocations_only_one_send(self):
        def overlap(*args, **kwargs):
            self.send.side_effect = None
            with self.assertRaisesRegex(RuntimeError, "pending"):
                self.invoke()

        self.send.side_effect = overlap
        self.assertEqual(self.invoke(), "submitted")
        self.assertEqual(self.invoke(), "duplicate-or-stale")
        self.send.assert_called_once()
        self.assertIsInstance(
            self.send.call_args.kwargs["retry_strategy"],
            func.oci.retry.NoneRetryStrategy,
        )

    def test_ambiguous_submission_holds_retry_until_lease_expires(self):
        self.send.side_effect = TimeoutError
        with patch.object(func, "time", return_value=1000):
            with self.assertRaises(TimeoutError):
                self.invoke()
            self.send.side_effect = None
            with self.assertRaisesRegex(RuntimeError, "pending"):
                self.invoke()
        self.send.assert_called_once()
        with patch.object(func, "time", return_value=1121):
            self.assertEqual(self.invoke(), "submitted")
        self.assertEqual(self.invoke(reset), "submitted")
        self.assertIn("Historical context", self.send.call_args.args[0].body_html)

    def test_preview_and_live_are_separate(self):
        os.environ["PILOT_PREVIEW"] = "1"
        self.assertEqual(self.invoke(), "preview-stored")
        self.send.assert_not_called()
        os.environ["PILOT_PREVIEW"] = "0"
        self.assertEqual(self.invoke(), "submitted")

    def test_invalid_mode_never_sends(self):
        for mode in ("", "false", "2"):
            os.environ["PILOT_PREVIEW"] = mode
            with self.assertRaises(ValueError):
                self.invoke()
        self.send.assert_not_called()

    def test_missing_mode_defaults_to_preview(self):
        del os.environ["PILOT_PREVIEW"]
        self.assertEqual(self.invoke(), "preview-stored")
        self.send.assert_not_called()

    def test_optional_identity_mask_includes_state(self):
        os.environ["MASK_IDENTITY"] = "1"
        self.invoke()
        for value in ("ExampleUser", "example-source"):
            self.assertNotIn(value, self.send.call_args.args[0].body_html)
            self.assertNotIn(value, str(self.store.items))

    def test_write_failure_after_send_blocks_immediate_duplicate(self):
        def fail_final_write(*args, **kwargs):
            self.store.reject = True

        self.send.side_effect = fail_final_write
        with self.assertRaises(func.oci.exceptions.ServiceError):
            self.invoke()
        self.store.reject = False
        with self.assertRaisesRegex(RuntimeError, "pending"):
            self.invoke()
        self.send.assert_called_once()

    def test_oversized_input_fails_before_storage(self):
        with self.assertRaisesRegex(ValueError, "too large"):
            func.handler(None, io.BytesIO(b" " * (1024 * 1024 + 1)))
        self.assertFalse(self.store.items)

    def test_live_deploy_contract(self):
        from pathlib import Path

        source = Path("orm/main.tf").read_text()
        self.assertIn("var.mask_identity", source)
        self.assertIn("var.preview_only ||", source)
        self.assertIn("var.image_digest", source)
        self.assertIn("endswith(lower(address)", source)
        self.assertIn("sha256:[0-9a-f]{64}", source)

    def test_mask_migration_does_not_restore_identity_in_reservation(self):
        self.invoke()
        os.environ["MASK_IDENTITY"] = "1"
        self.send.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            self.invoke(reset)
        self.assertNotIn("ExampleUser", str(self.store.items))
        self.assertNotIn("example-source", str(self.store.items))

    def test_invalid_mask_setting_cannot_expose_identity(self):
        os.environ["MASK_IDENTITY"] = "yes"
        with self.assertRaises(ValueError):
            self.invoke()
        self.send.assert_not_called()

    def test_conflicting_stream_metadata_rejected(self):
        with self.assertRaises(ValueError):
            self.invoke(dict(fire, dedupeKey="different"))
        self.send.assert_not_called()
