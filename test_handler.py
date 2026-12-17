import io
import json
import os
import unittest
from unittest.mock import Mock, patch

from function import func
from test_alert import fire, reset


class Handler(unittest.TestCase):
    def test_pipeline(self):
        env = dict(
            ALARM_ID="demo",
            STATE_NAMESPACE="test",
            STATE_BUCKET="test",
            FROM_EMAIL="a@example.org",
            TO_EMAIL="b@example.org",
            SENDER_COMPARTMENT="demo",
        )
        with (
            patch.dict(os.environ, env),
            patch("function.func.oci.auth.signers.get_resource_principals_signer"),
            patch("function.func.oci.object_storage.ObjectStorageClient") as storage,
            patch("function.func.EmailDPClient") as client,
        ):
            store = storage.return_value
            send = client.return_value.submit_email
            store.get_object.side_effect = func.oci.exceptions.ServiceError(
                404, "ObjectNotFound", {}, "missing"
            )

            def invoke(e):
                return func.handler(None, io.BytesIO(json.dumps(e).encode()))

            send.side_effect = RuntimeError
            self.assertRaises(RuntimeError, invoke, fire)
            store.put_object.assert_not_called()
            send.side_effect = None
            self.assertEqual(invoke(fire), "submitted")
            self.assertEqual(store.put_object.call_args.kwargs, {"if_none_match": "*"})
            store.get_object.side_effect = None
            store.get_object.return_value = Mock(
                headers={"etag": "version1"},
                data=Mock(content=store.put_object.call_args.args[3]),
            )
            self.assertEqual(invoke({"Message": json.dumps(reset)}), "submitted")
            self.assertIn("Historical", send.call_args.args[0].body_html)
            self.assertEqual(
                store.put_object.call_args.kwargs, {"if_match": "version1"}
            )
            self.assertNotEqual(func.key(fire), func.key(dict(fire, dedupekey="other")))
            self.assertRaises(
                ValueError,
                invoke,
                dict(fire, alarmMetaData=[dict(fire["alarmMetaData"][0], id="other")]),
            )


class LiveFormat(unittest.TestCase):
    def test_native_key(self):
        actual = dict(fire)
        actual["dedupeKey"] = actual.pop("dedupekey")
        self.assertEqual(func.key(actual), func.key(fire))

    def test_native_shape_and_preview(self):
        actual = json.loads(json.dumps(fire))
        actual["dedupeKey"] = actual.pop("dedupekey")
        actual["notificationType"] = actual["alarmMetaData"][0].pop("notificationType")
        self.assertEqual(func.key(actual), func.key(fire))
        with (
            patch.dict(
                os.environ,
                dict(
                    ALARM_ID="demo",
                    STATE_NAMESPACE="test",
                    STATE_BUCKET="test",
                    PILOT_PREVIEW="1",
                ),
            ),
            patch("function.func.oci.auth.signers.get_resource_principals_signer"),
            patch("function.func.oci.object_storage.ObjectStorageClient") as storage,
            patch("function.func.EmailDPClient") as client,
        ):
            store = storage.return_value
            store.get_object.side_effect = func.oci.exceptions.ServiceError(
                404, "ObjectNotFound", {}, "missing"
            )
            self.assertEqual(
                func.handler(None, io.BytesIO(json.dumps(actual).encode())),
                "preview-stored",
            )
            self.assertIn(b"ExampleUser", store.put_object.call_args_list[0].args[3])
            client.assert_not_called()
