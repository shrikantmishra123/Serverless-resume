import importlib.util
import json
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import MagicMock, patch


class CounterTests(unittest.TestCase):
    def test_handler_atomically_increments_and_returns_count(self):
        table = MagicMock()
        table.update_item.return_value = {"Attributes": {"visits": 42}}
        dynamodb = MagicMock()
        dynamodb.Table.return_value = table
        boto3 = types.SimpleNamespace(resource=MagicMock(return_value=dynamodb))
        path = Path(__file__).resolve().parents[1] / "api" / "handler.py"
        spec = importlib.util.spec_from_file_location("resume_handler", path)
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"boto3": boto3}), patch.dict(os.environ, {"TABLE_NAME": "counter"}):
            spec.loader.exec_module(module)
            response = module.handler({}, None)

        boto3.resource.assert_called_once_with("dynamodb")
        dynamodb.Table.assert_called_once_with("counter")
        table.update_item.assert_called_once_with(
            Key={"id": "visits"},
            UpdateExpression="ADD visits :increment",
            ExpressionAttributeValues={":increment": 1},
            ReturnValues="UPDATED_NEW",
        )
        self.assertEqual(response["statusCode"], 200)
        self.assertEqual(response["headers"]["Cache-Control"], "no-store")
        self.assertEqual(json.loads(response["body"]), {"count": 42})


if __name__ == "__main__":
    unittest.main()