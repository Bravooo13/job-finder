"""apply keeps one browser and takes applications queued later, until the window is closed (runner.run_queue watch=True)."""
from jobfinder.apply import runner


class FakeDriver:
    """Stands in for the browser: idle() is where the run waits; each call can queue a job or close the window."""

    def __init__(self, store, plan):
        self.store, self.plan, self.idles, self.pages = store, list(plan), 0, 0

    def new_page(self):
        self.pages += 1

    def close_page(self):
        pass

    def keep_open(self):
        pass

    def idle(self, seconds):
        self.idles += 1
        step = self.plan.pop(0) if self.plan else "close"
        if step == "queue":
            queue(self.store, f"https://boards.greenhouse.io/acme/jobs/{self.idles}")
        return step != "close"

    def finish(self):
        pass


def queue(store, url):
    jid, _ = store.upsert_job({"url": url, "title": "Data Intern", "company": "Acme", "platform": "greenhouse"})
    return store.queue_application({"id": jid, "title": "Data Intern", "company": "Acme"}, url, "greenhouse", False)


def test_watch_takes_jobs_queued_later_and_stops_when_the_window_closes(private, monkeypatch):
    import jobfinder.store as store

    ran = []
    monkeypatch.setattr(runner, "run", lambda app, d: ran.append(app["id"]) or store.report(app["id"], "needs_you", summary="test"))
    monkeypatch.setattr(runner.time, "sleep", lambda s: None)
    first = queue(store, "https://boards.greenhouse.io/acme/jobs/100")
    # idle calls: wait (nothing new) -> a job gets queued -> the alive check before the next claim -> window closed
    d = FakeDriver(store, ["wait", "queue", "wait", "close"])
    seen = []
    out = runner.run_queue(d, limit=10, watch=True, on_result=seen.append)
    assert ran[0] == first and len(ran) == 2, ran
    assert [r["id"] for r in out] == ran == [r["id"] for r in seen]
    assert not store.applications({"queued", "running"}), "nothing is left claimed when the window closes"


def test_without_watch_it_ends_when_the_queue_is_empty(private, monkeypatch):
    import jobfinder.store as store

    monkeypatch.setattr(runner, "run", lambda app, d: store.report(app["id"], "needs_you", summary="test"))
    queue(store, "https://boards.greenhouse.io/acme/jobs/200")
    d = FakeDriver(store, [])
    assert len(runner.run_queue(d, limit=10, watch=False)) == 1 and d.idles == 0
