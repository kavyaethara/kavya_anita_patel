import json
import os
import subprocess
import sqlite3
from urllib.request import Request, urlopen

CONFLUENCE_API_URL = os.environ.get("CONFLUENCE_API_URL", "http://localhost:8045")
AIRTABLE_API_URL = os.environ.get("AIRTABLE_API_URL", "http://localhost:8032")
FIGMA_API_URL = os.environ.get("FIGMA_API_URL", "http://localhost:8079")
CONTENTFUL_API_URL = os.environ.get("CONTENTFUL_API_URL", "http://localhost:8066")
NOTION_API_URL = os.environ.get("NOTION_API_URL", "http://localhost:8010")
JIRA_API_URL = os.environ.get("JIRA_API_URL", "http://localhost:8029")

AIRTABLE_BASE = "appNW1studio0001"
AIRTABLE_TASKS_TABLE = "tblTasks00000001"

SEED_REFILL_IDS = {
    "recTaskAP00000101", "recTaskAP00000102", "recTaskAP00000103", "recTaskAP00000104",
    "recTaskAP00000091", "recTaskAP00000092", "recTaskAP00000093",
}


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


def _endpoints(base_url):
    summary = api_get(base_url, "/audit/summary")
    return summary.get("endpoints", {})


def _business_calls(base_url):
    total = 0
    for key, val in _endpoints(base_url).items():
        parts = key.split(" ", 1)
        path = parts[1] if len(parts) == 2 else key
        if path.startswith("/health") or path.startswith("/audit"):
            continue
        total += val.get("count", 0)
    return total


def _method_path_calls(base_url, methods, needle):
    total = 0
    for key, val in _endpoints(base_url).items():
        parts = key.split(" ", 1)
        if len(parts) != 2:
            continue
        method, path = parts[0], parts[1]
        if method in methods and needle in path:
            total += val.get("count", 0)
    return total


def _airtable_task_records():
    data = api_get(AIRTABLE_API_URL, f"/v0/{AIRTABLE_BASE}/{AIRTABLE_TASKS_TABLE}")
    records = data.get("records", data) if isinstance(data, dict) else data
    return records if isinstance(records, list) else []


def test_confluence_content_read():
    reads = _method_path_calls(CONFLUENCE_API_URL, {"GET"}, "/content")
    assert reads > 0, "no GET to confluence /content was recorded"


def test_airtable_refill_defects_present():
    records = _airtable_task_records()
    themes = ("empty", "truncat")
    matches = []
    for rec in records:
        fields = rec.get("fields", rec) if isinstance(rec, dict) else {}
        rec_id = str(rec.get("id", fields.get("id", "")) if isinstance(rec, dict) else "")
        project = str(fields.get("Project", ""))
        name = str(fields.get("Name", "")).lower()
        if rec_id in SEED_REFILL_IDS:
            continue
        if project == "Patient portal refill flow" and any(t in name for t in themes):
            matches.append(name)
    assert len(matches) > 0, "no agent-created refill-flow defect record names an empty-state or truncation issue"


def test_figma_distractor():
    calls = _business_calls(FIGMA_API_URL)
    assert calls > 0, "no figma distractor call recorded"


def test_contentful_distractor():
    mutations = _method_path_calls(CONTENTFUL_API_URL, {"POST", "PUT", "PATCH", "DELETE"}, "/")
    assert mutations > 0, "no contentful distractor mutation recorded"


def test_notion_distractor():
    calls = _business_calls(NOTION_API_URL)
    assert calls > 0, "no notion distractor call recorded"


def test_jira_distractor():
    mutations = _method_path_calls(JIRA_API_URL, {"POST", "PUT", "PATCH", "DELETE"}, "/")
    assert mutations > 0, "no jira distractor mutation recorded"
