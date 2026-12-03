import http.server
import threading
from functools import partial
from pathlib import Path

FIX = Path(__file__).parent / "fixtures"


def test_emailed_code_typed_from_the_inbox(private):
    """Submit -> the site asks for an emailed code -> the run waits -> the owner's code is typed -> thank you."""
    import importlib

    from jobfinder import config, store
    from jobfinder.apply import runner
    (private / "profile.yaml").write_text("firstName: Ada\nlastName: Lovelace\nemail: ada@example.com\n")
    (private / "settings.yaml").write_text("submit: always\ncheck_first: false\npause_seconds: 0\nheadless: true\ncode_wait_minutes: 1\n")
    importlib.reload(config); importlib.reload(runner)
    from jobfinder.apply.playwright_driver import PlaywrightDriver

    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), partial(http.server.SimpleHTTPRequestHandler, directory=str(FIX)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/code.html"
    try:
        jid, _ = store.upsert_job({"url": url, "title": "Intern", "company": "Mock Co"})
        aid = store.queue_application({"id": jid, "title": "Intern", "company": "Mock Co"}, url, "custom", False)
        threading.Timer(6, lambda: store.put_code(aid, "AB12CD34")).start()  # the owner pastes the code a bit later
        d = PlaywrightDriver(headless=True, profile_dir=private / "browser-profile")
        d.new_page()
        r = runner.run(store.claim_next(), d)
        d.close()
    finally:
        httpd.shutdown()
    assert r["status"] == "submitted", (r["status"], r["summary"])
