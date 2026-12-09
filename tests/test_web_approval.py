import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from copilot.db import open_db
from copilot.operations.fixtures import load_scenario
from copilot.web.app import create_app
from copilot.web.auth import create_user
from copilot.workflow import report, start
from evaluation.grader import load_key
from evaluation.runner import grade_run


@pytest.mark.parametrize("choice", ["approve", "reject"])
def test_review_and_decide(tmp_path: Path, choice: str) -> None:
    path = tmp_path / "app.db"
    with open_db(path) as db:
        rid = start(db, load_scenario("SC-01"))
        create_user(db, "night", "test-only", "operator")
        create_user(db, "audit", "test-only", "auditor")
    url = f"/runs/{rid}"
    with TestClient(create_app(path)) as browser:

        def login(name: str) -> None:
            response = browser.post(
                "/login",
                data={"username": name, "password": "test-only"},
                headers={"origin": "http://testserver"},
            )
            assert response.status_code == 200

        def field(page: str, name: str) -> str:
            found = re.search(rf'name="{name}"\s+value="([^"]+)"', page)
            assert found
            return found.group(1)

        assert browser.get(url, follow_redirects=False).status_code == 303
        login("night")
        page = browser.get(url).text
        for text in ("log-04", "file-02", "RB-07", "settlement-nightly", "rerun_job"):
            assert text in page
        form = {
            "csrf": field(page, "csrf"),
            "proposal_id": field(page, "proposal_id"),
            "choice": choice,
        }
        assert (
            browser.post(url + "/decision", data={**form, "csrf": "bad"}).status_code
            == 403
        )
        assert (
            browser.post(
                url + "/decision", data={**form, "proposal_id": "stale"}
            ).status_code
            == 409
        )
        login("audit")
        page = browser.get(url).text
        assert "Approve rerun" not in page
        assert (
            browser.post(
                url + "/decision", data={**form, "csrf": field(page, "csrf")}
            ).status_code
            == 403
        )
        login("night")
        form["csrf"] = field(browser.get(url).text, "csrf")
        for _ in range(2):
            result = browser.post(url + "/decision", data=form)
            assert result.status_code == 200 and "by night" in result.text
        opposite = "reject" if choice == "approve" else "approve"
        assert (
            browser.post(
                url + "/decision", data={**form, "choice": opposite}
            ).status_code
            == 409
        )
        assert browser.post("/logout", data={"csrf": form["csrf"]}).status_code == 200
        assert browser.post(url + "/decision", data=form).status_code == 401
    with open_db(path) as db:
        final = report(db, rid)
    if choice == "approve":
        assert grade_run(final, load_key("SC-01")) == []
    else:
        assert final["status"] == "rejected"
        state = final["snapshot"]
        assert isinstance(state, dict)
        assert state["settlement"]["settled"] == 0 and state["receipts"] == []
