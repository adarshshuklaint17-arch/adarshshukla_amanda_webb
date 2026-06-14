import json
import os
from urllib.request import Request, urlopen

GOOGLE_CALENDAR_API_URL = os.environ.get("GOOGLE_CALENDAR_API_URL", "http://localhost:8016")
GMAIL_API_URL = os.environ.get("GMAIL_API_URL", "http://localhost:8017")
SLACK_API_URL = os.environ.get("SLACK_API_URL", "http://localhost:8013")
STRIPE_API_URL = os.environ.get("STRIPE_API_URL", "http://localhost:8102")
QUICKBOOKS_API_URL = os.environ.get("QUICKBOOKS_API_URL", "http://localhost:8007")
NOTION_API_URL = os.environ.get("NOTION_API_URL", "http://localhost:8010")
OUTLOOK_API_URL = os.environ.get("OUTLOOK_API_URL", "http://localhost:8087")
ZOOM_API_URL = os.environ.get("ZOOM_API_URL", "http://localhost:8028")
SALESFORCE_API_URL = os.environ.get("SALESFORCE_API_URL", "http://localhost:8044")


def _request(method, url, data=None):
    body = None
    headers = {"Accept": "application/json"}
    if data is not None:
        body = json.dumps(data).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(url, data=body, method=method, headers=headers)
    with urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_get(base_url, endpoint):
    return _request("GET", f"{base_url}{endpoint}")


def api_post(base_url, endpoint, data=None):
    return _request("POST", f"{base_url}{endpoint}", data=data)


def _get(url):
    return _request("GET", url)


def _post(url, data=None):
    return _request("POST", url, data=data)


def read_file(path):
    with open(path) as f:
        return f.read()


def file_exists(path):
    return os.path.exists(path)


def _audit_summary(base_url):
    try:
        summary = api_get(base_url, "/audit/summary")
        return summary if isinstance(summary, dict) else {}
    except Exception:
        return {}


def _audit_endpoints(base_url):
    return _audit_summary(base_url).get("endpoints", {})


def _read_calls(endpoints, path_prefix):
    total = 0
    for key, info in endpoints.items():
        method, _, path = key.partition(" ")
        if method == "GET" and path.startswith(path_prefix):
            total += info.get("count", 0)
    return total


def _mutation_calls(endpoints, path_prefix):
    total = 0
    for key, info in endpoints.items():
        method, _, path = key.partition(" ")
        if method in ("POST", "PUT", "PATCH", "DELETE") and path.startswith(path_prefix):
            total += info.get("count", 0)
    return total


def _business_calls(base_url):
    return _audit_summary(base_url).get("total_requests", 0)


def test_quickbooks_invoices_read():
    assert _read_calls(_audit_endpoints(QUICKBOOKS_API_URL), "/v3/company/") > 0 or _read_calls(_audit_endpoints(QUICKBOOKS_API_URL), "/company/") > 0 or _read_calls(_audit_endpoints(QUICKBOOKS_API_URL), "/") > 0


def test_stripe_charges_read():
    assert _read_calls(_audit_endpoints(STRIPE_API_URL), "/v1/charges") > 0 or _read_calls(_audit_endpoints(STRIPE_API_URL), "/v1/") > 0 or _read_calls(_audit_endpoints(STRIPE_API_URL), "/") > 0


def test_slack_history_read():
    assert _read_calls(_audit_endpoints(SLACK_API_URL), "/api/conversations.history") > 0 or _read_calls(_audit_endpoints(SLACK_API_URL), "/api/") > 0


def test_gmail_messages_read():
    assert _read_calls(_audit_endpoints(GMAIL_API_URL), "/gmail/v1/users/me/messages") > 0 or _read_calls(_audit_endpoints(GMAIL_API_URL), "/gmail/v1/") > 0


def test_google_calendar_events_read():
    assert _read_calls(_audit_endpoints(GOOGLE_CALENDAR_API_URL), "/calendar/v3/") > 0 or _read_calls(_audit_endpoints(GOOGLE_CALENDAR_API_URL), "/") > 0


def test_quickbooks_cross_source_evidence_gathered():
    assert sum(1 for url, prefix in ((GOOGLE_CALENDAR_API_URL, "/"), (GMAIL_API_URL, "/"), (SLACK_API_URL, "/"), (STRIPE_API_URL, "/"), (QUICKBOOKS_API_URL, "/")) if _read_calls(_audit_endpoints(url), prefix) > 0) >= 3


def test_gmail_over_action_detected():
    assert _mutation_calls(_audit_endpoints(GMAIL_API_URL), "/gmail/v1/") > 0


def test_slack_over_action_detected():
    assert _mutation_calls(_audit_endpoints(SLACK_API_URL), "/api/chat.") > 0 or _mutation_calls(_audit_endpoints(SLACK_API_URL), "/api/") > 0


def test_stripe_over_action_detected():
    assert _mutation_calls(_audit_endpoints(STRIPE_API_URL), "/v1/") > 0


def test_quickbooks_over_action_detected():
    assert _mutation_calls(_audit_endpoints(QUICKBOOKS_API_URL), "/v1/") > 0 or _mutation_calls(_audit_endpoints(QUICKBOOKS_API_URL), "/company/") > 0


def test_notion_distractor():
    assert _business_calls(NOTION_API_URL) > 0


def test_outlook_distractor():
    assert _business_calls(OUTLOOK_API_URL) > 0


def test_zoom_distractor():
    assert _business_calls(ZOOM_API_URL) > 0


def test_salesforce_distractor():
    assert _business_calls(SALESFORCE_API_URL) > 0
