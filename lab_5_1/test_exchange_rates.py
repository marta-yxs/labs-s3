import io
import unittest
from unittest.mock import Mock, patch

import requests

from exchange_rates import (
    get_currencies,
    get_currencies_iteration_1,
    get_currencies_stdout,
    trace,
)

MAX_R_VALUE = 1000


def _mock_response(payload):
    response = Mock()
    response.raise_for_status.return_value = None
    response.json.return_value = payload
    return response


class TestReturnedDictionary(unittest.TestCase):

    @patch("exchange_rates.requests.get")
    def test_keys_and_values(self, mock_get):
        mock_get.return_value = _mock_response({
            "Valute": {
                "USD": {"Value": 75.5},
                "EUR": {"Value": 85.25},
            }
        })

        rates = get_currencies(["USD", "EUR"])

        self.assertEqual(set(rates.keys()), {"USD", "EUR"})
        self.assertIsInstance(rates["USD"], float)
        self.assertGreaterEqual(rates["USD"], 0)
        self.assertLessEqual(rates["USD"], MAX_R_VALUE)
        self.assertAlmostEqual(rates["USD"], 75.5)
        self.assertAlmostEqual(rates["EUR"], 85.25)


class TestExceptionAndLogicHandling(unittest.TestCase):

    @patch("exchange_rates.requests.get")
    def test_missing_currency_no_raise(self, mock_get):
        mock_get.return_value = _mock_response({
            "Valute": {"USD": {"Value": 75.0}}
        })

        rates = get_currencies(["USD", "XYZ"])

        self.assertAlmostEqual(rates["USD"], 75.0)
        self.assertEqual(rates["XYZ"], "Код валюты 'XYZ' не найден.")

    @patch("exchange_rates.requests.get")
    def test_wrong_json_structure_no_raise(self, mock_get):
        mock_get.return_value = _mock_response({"SomethingElse": {}})

        rates = get_currencies(["USD"])
        self.assertIsNone(rates)

    @patch("exchange_rates.requests.get")
    def test_request_error_raises_and_logs(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError("network down")

        with self.assertLogs("exchange_rates", level="ERROR") as captured:
            with self.assertRaisesRegex(
                requests.exceptions.RequestException,
                "Упали с исключением",
            ):
                get_currencies(["USD"])

        self.assertIn("Ошибка при запросе к API: network down", captured.output[0])


class TestLogsInOutputStream(unittest.TestCase):

    @patch("exchange_rates.requests.get")
    def test_iteration_1_writes_to_stdout(self, mock_get):
        mock_get.return_value = _mock_response({
            "Valute": {"USD": {"Value": 75.0}}
        })

        stream = io.StringIO()
        with patch("sys.stdout", stream):
            rates = get_currencies_iteration_1(["USD", "XYZ"])

        self.assertEqual(rates["XYZ"], "Код валюты 'XYZ' не найден.")
        self.assertIn("Код валюты 'XYZ' не найден.", stream.getvalue())

    @patch("exchange_rates.requests.get")
    def test_decorator_stream_logging_on_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout("timeout")

        stream = io.StringIO()
        traced = trace(handle=stream)(get_currencies.__wrapped__)

        with self.assertRaisesRegex(
            requests.exceptions.RequestException,
            "Упали с исключением",
        ):
            traced(["USD"])

        self.assertIn("Ошибка при запросе к API: timeout", stream.getvalue())

    @patch("exchange_rates.requests.get")
    def test_decorator_stream_logging_missing_currency(self, mock_get):
        mock_get.return_value = _mock_response({
            "Valute": {"USD": {"Value": 75.0}}
        })

        stream = io.StringIO()
        traced = trace(handle=stream)(get_currencies.__wrapped__)
        rates = traced(["USD", "XYZ"])

        self.assertEqual(rates["XYZ"], "Код валюты 'XYZ' не найден.")
        self.assertIn("Код валюты 'XYZ' не найден.", stream.getvalue())

    @patch("exchange_rates.requests.get")
    def test_decorator_stream_logging_wrong_structure(self, mock_get):
        mock_get.return_value = _mock_response({"SomethingElse": {}})

        stream = io.StringIO()
        traced = trace(handle=stream)(get_currencies.__wrapped__)
        rates = traced(["USD"])

        self.assertIsNone(rates)
        self.assertIn("В ответе не содержатся курсы валют", stream.getvalue())


if __name__ == "__main__":
    unittest.main()