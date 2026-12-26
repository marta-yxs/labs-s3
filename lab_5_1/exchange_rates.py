import functools
import logging
import sys

import requests

logger = logging.getLogger("exchange_rates")


def trace(func=None, *, handle=sys.stdout):
    def decorator(f):
        @functools.wraps(f)
        def inner(*args, **kwargs):
            is_stream = hasattr(handle, "write") and not (
                hasattr(handle, "info")
                or hasattr(handle, "error")
                or hasattr(handle, "warning")
            )

            def log(level, message):
                if is_stream:
                    handle.write(message + "\n")
                else:
                    getattr(handle, level)(message)

            try:
                result = f(*args, **kwargs)
            except requests.exceptions.RequestException as e:
                log("error", f"Ошибка при запросе к API: {e}")
                raise requests.exceptions.RequestException(
                    "Упали с исключением"
                ) from e
            else:
                if result is None:
                    log("error", "В ответе не содержатся курсы валют")
                elif isinstance(result, dict):
                    for value in result.values():
                        if isinstance(value, str) and value.startswith("Код валюты"):
                            log("warning", value)
                return result

        return inner

    if func is not None:
        return decorator(func)
    return decorator


def get_currencies_iteration_1(
    currency_codes,
    url="https://www.cbr-xml-daily.ru/daily_json.js",
):
    try:
        response = requests.get(url)
        response.raise_for_status()
        payload = response.json()
    except requests.exceptions.RequestException as e:
        sys.stdout.write(f"Ошибка при запросе к API: {e}\n")
        raise requests.exceptions.RequestException("Упали с исключением") from e

    valute = payload.get("Valute") if isinstance(payload, dict) else None
    if not isinstance(valute, dict):
        sys.stdout.write("В ответе не содержатся курсы валют\n")
        return None

    selected = {}
    for code in currency_codes:
        if code in valute and "Value" in valute[code]:
            selected[code] = valute[code]["Value"]
        else:
            msg = f"Код валюты '{code}' не найден."
            sys.stdout.write(msg + "\n")
            selected[code] = msg
    return selected


def _get_currencies_core(
    currency_codes,
    url="https://www.cbr-xml-daily.ru/daily_json.js",
):
    response = requests.get(url)
    response.raise_for_status()
    payload = response.json()

    valute = payload.get("Valute") if isinstance(payload, dict) else None
    if not isinstance(valute, dict):
        return None

    selected = {}
    for code in currency_codes:
        if code in valute and "Value" in valute[code]:
            selected[code] = valute[code]["Value"]
        else:
            selected[code] = f"Код валюты '{code}' не найден."
    return selected


@trace(handle=sys.stdout)
def get_currencies_stdout(
    currency_codes,
    url="https://www.cbr-xml-daily.ru/daily_json.js",
):
    return _get_currencies_core(currency_codes, url)


@trace(handle=logger)
def get_currencies(
    currency_codes,
    url="https://www.cbr-xml-daily.ru/daily_json.js",
):
    return _get_currencies_core(currency_codes, url)