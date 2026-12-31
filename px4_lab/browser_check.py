"""Run the built React dashboard against the observer during a CI flight."""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread


class Dashboard:
    def __init__(self):
        from playwright.sync_api import sync_playwright

        self.http = ThreadingHTTPServer(
            ("127.0.0.1", 5173), partial(SimpleHTTPRequestHandler, directory="dist")
        )
        Thread(target=self.http.serve_forever, daemon=True).start()
        self.manager = sync_playwright().start()
        self.browser = self.manager.chromium.launch(channel="chrome")
        self.page = self.browser.new_page(viewport={"width": 1440, "height": 960})
        self.page.set_default_timeout(12000)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.route("**/*.tile.openstreetmap.org/**", lambda route: route.abort())

    def airborne(self):
        self.page.goto(
            "http://127.0.0.1:5173/#/monitoring", wait_until="domcontentloaded"
        )
        self.page.get_by_text(
            "PX4 · MAVLink loopback · Altitude MSL", exact=True
        ).wait_for()
        self.page.locator(".leaflet-marker-icon").first.wait_for()
        self.page.locator("tbody").get_by_text("DRN-001", exact=True).first.wait_for()
        self.page.screenshot(path="flights/monitor.png", full_page=True)
        self.page.goto("http://127.0.0.1:5173/#/alerts", wait_until="domcontentloaded")
        print("X500 dashboard visible", flush=True)

    def alert(self, expected):
        self.page.locator("tbody").get_by_text(expected, exact=True).first.wait_for()
        print("Dashboard received", expected, flush=True)

    def verify(self):
        self.page.screenshot(path="flights/alerts.png", full_page=True)
        assert not self.errors, self.errors

    def close(self):
        self.browser.close()
        self.manager.stop()
        self.http.shutdown()
        self.http.server_close()
