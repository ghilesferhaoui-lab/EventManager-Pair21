"""End-to-end tests: real browser -> nginx -> FastAPI -> PostgreSQL.

Run with the stack up (nginx on 8081, backend port-forward on 8000):
    pytest tests/test_e2e_selenium.py -v
"""
import json
import os
import shutil
import subprocess
import urllib.request
import uuid

import pytest

selenium = pytest.importorskip("selenium")

from selenium import webdriver  # noqa: E402
from selenium.webdriver.common.by import By  # noqa: E402
from selenium.webdriver.firefox.options import Options  # noqa: E402
from selenium.webdriver.support import expected_conditions as EC  # noqa: E402
from selenium.webdriver.support.ui import WebDriverWait  # noqa: E402

BASE_URL = os.getenv("E2E_BASE_URL", "http://localhost:8081").rstrip("/")


def _app_is_up():
    try:
        with urllib.request.urlopen(BASE_URL + "/index.html", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


pytestmark = pytest.mark.skipif(
    not _app_is_up(), reason="E2E target not reachable at " + BASE_URL
)


@pytest.fixture
def driver():
    options = Options()
    options.add_argument("-headless")
    drv = webdriver.Firefox(options=options)
    drv.implicitly_wait(2)
    yield drv
    drv.quit()


def api_get(path):
    with urllib.request.urlopen(BASE_URL + path, timeout=5) as r:
        return json.loads(r.read().decode())


def wait(drv, seconds=10):
    return WebDriverWait(drv, seconds)


# ---------------------------------------------------------------------------
# 1. Catalog page
# ---------------------------------------------------------------------------
def test_catalog_page_title_and_header(driver):
    driver.get(BASE_URL + "/index.html")
    assert "Event Manager" in driver.title
    assert driver.find_element(By.ID, "page-title").text == "Event Catalog"


def test_catalog_search_filters_events(driver):
    unique = "Filter" + uuid.uuid4().hex[:8]
    driver.get(BASE_URL + "/create-event.html")
    driver.find_element(By.ID, "title").send_keys(unique)
    driver.find_element(By.ID, "location").send_keys("Batna")
    driver.find_element(By.ID, "capacity").send_keys("20")
    driver.find_element(By.ID, "submit-btn").click()
    wait(driver).until(EC.url_contains("event-details"))

    driver.get(BASE_URL + "/index.html")
    wait(driver).until(EC.presence_of_element_located((By.CLASS_NAME, "event-card")))
    driver.find_element(By.ID, "search").send_keys(unique)
    cards = driver.find_elements(By.CLASS_NAME, "event-card")
    assert len(cards) == 1
    assert unique in cards[0].text


# ---------------------------------------------------------------------------
# 2. Create-event workflow + persistence
# ---------------------------------------------------------------------------
def test_create_event_workflow_and_persistence(driver):
    title = "DevOps Summit " + uuid.uuid4().hex[:8]

    driver.get(BASE_URL + "/create-event.html")
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "location").send_keys("Constantine")
    driver.find_element(By.ID, "capacity").send_keys("150")
    driver.find_element(By.ID, "submit-btn").click()

    # Redirected to the details page, which shows the stored event
    wait(driver).until(EC.url_contains("event-details"))
    wait(driver).until(
        EC.text_to_be_present_in_element((By.ID, "event-title"), title)
    )

    # Persisted: the API (through nginx) returns it
    titles = [e["title"] for e in api_get("/events/")]
    assert title in titles


@pytest.mark.skipif(
    shutil.which("kubectl") is None, reason="kubectl not available"
)
def test_created_event_is_stored_in_postgres(driver):
    title = "PgCheck " + uuid.uuid4().hex[:8]

    driver.get(BASE_URL + "/create-event.html")
    driver.find_element(By.ID, "title").send_keys(title)
    driver.find_element(By.ID, "location").send_keys("Setif")
    driver.find_element(By.ID, "capacity").send_keys("30")
    driver.find_element(By.ID, "submit-btn").click()
    wait(driver).until(EC.url_contains("event-details"))

    query = "SELECT count(*) FROM events WHERE title = '%s';" % title
    result = subprocess.run(
        [
            "kubectl", "exec", "deploy/postgres-deployment", "--",
            "psql", "-U", "postgres", "-d", "eventsdb", "-t", "-A", "-c", query,
        ],
        capture_output=True, text=True, timeout=30,
    )
    if result.returncode != 0:
        pytest.skip("cannot query PostgreSQL: " + result.stderr.strip())
    assert result.stdout.strip() == "1"


# ---------------------------------------------------------------------------
# 3. Negative path: the form shows the API error
# ---------------------------------------------------------------------------
def test_invalid_event_shows_error_and_stays_on_page(driver):
    driver.get(BASE_URL + "/create-event.html")
    driver.find_element(By.ID, "title").send_keys("ab")  # too short (min 3)
    driver.find_element(By.ID, "location").send_keys("Algiers")
    driver.find_element(By.ID, "capacity").send_keys("10")
    driver.find_element(By.ID, "submit-btn").click()

    wait(driver).until(
        EC.visibility_of_element_located((By.ID, "error-msg"))
    )
    assert "create-event" in driver.current_url


# ---------------------------------------------------------------------------
# 4. Participants page
# ---------------------------------------------------------------------------
def test_add_participant_appears_in_roster(driver):
    name = "Tester" + uuid.uuid4().hex[:6]
    email = name.lower() + "@example.com"

    driver.get(BASE_URL + "/participants.html")
    driver.find_element(By.ID, "name").send_keys(name)
    driver.find_element(By.ID, "email").send_keys(email)
    driver.find_element(By.ID, "submit-btn").click()

    wait(driver).until(
        EC.visibility_of_element_located((By.ID, "success-msg"))
    )
    wait(driver).until(
        EC.text_to_be_present_in_element((By.ID, "roster"), name)
    )
