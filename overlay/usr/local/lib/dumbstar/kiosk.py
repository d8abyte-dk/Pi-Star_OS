#!/usr/bin/env python3
"""DUMB Star kiosk: one full-screen WebKitGTK window on the Pi-Star dashboard.

Run inside cage by kiosk-session. Keyboard and mouse work as in any
browser window; there is no address bar, so it stays on the dashboard.
While the dashboard is not answering yet (early in boot), it retries.
"""

import glob
import os
import time
from urllib.parse import urlsplit

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import GLib, Gtk, WebKit2  # noqa: E402

URL = os.environ.get("KIOSK_URL", "https://localhost/")
RETRY_SECONDS = 5
LOAD_SECONDS = 30  # a page still loading after this is stuck
MAX_INCOMPLETE = 12  # incomplete loads in a row before starting a new browser
REFRESH_SECONDS = 24 * 3600  # start a new page process this often
SOFTWARE = os.environ.get("KIOSK_SOFTWARE") == "1"


def log(text):
    """Add a line to the log that survives a reboot (see kiosk-session)."""
    try:
        with open(os.environ.get("KIOSK_LOG", "/dev/null"), "a") as f:
            f.write(time.strftime("%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def log_memory():
    """Log free memory, and the memory and open files of each kiosk process."""
    with open("/proc/meminfo") as f:
        free = next(int(x.split()[1]) // 1024 for x in f if x.startswith("MemAvailable"))
    parts = [f"free {free} MB"]
    for proc in glob.glob("/proc/[0-9]*"):
        try:
            with open(proc + "/comm") as f:
                name = f.read().strip()
            if name != "cage" and not name.startswith(("WebKit", "python3")):
                continue
            with open(proc + "/status") as f:
                rss = next(int(x.split()[1]) // 1024 for x in f if x.startswith("VmRSS"))
            parts.append(f"{name} {rss} MB {len(os.listdir(proc + '/fd'))} files")
        except (OSError, StopIteration):
            continue
    log("memory: " + ", ".join(parts))
    return True


def main():
    context = WebKit2.WebContext.get_default()
    # The dashboard's certificate is self-signed, and this window only
    # ever loads the local dashboard: accept it rather than show an error.
    context.get_website_data_manager().set_tls_errors_policy(
        WebKit2.TLSErrorsPolicy.IGNORE
    )

    view = WebKit2.WebView.new_with_context(context)
    settings = view.get_settings()
    settings.set_enable_developer_extras(False)
    if SOFTWARE:
        settings.set_hardware_acceleration_policy(
            WebKit2.HardwareAccelerationPolicy.NEVER
        )

    # retry: a reload is scheduled; timer: the stuck-page timer, set while a
    # page loads; failed: pieces of that page that did not arrive;
    # incomplete: loads in a row that did not bring the whole page;
    # down: the dashboard is not answering at all
    state = {"retry": False, "timer": 0, "failed": [], "incomplete": 0, "down": False}

    def reload():
        state["retry"] = False
        view.load_uri(URL)
        return False

    def retry_later():
        if not state["retry"]:
            state["retry"] = True
            GLib.timeout_add_seconds(RETRY_SECONDS, reload)

    def stop_timer():
        if state["timer"]:
            GLib.source_remove(state["timer"])
            state["timer"] = 0

    # The page can arrive while its styles, scripts or images do not, or
    # never finish loading: it would stay half-drawn, so load it again. If
    # that keeps failing, the browser itself may be at fault: start a new one.
    def incomplete(why):
        state["incomplete"] += 1
        if state["incomplete"] == 1:
            log("page incomplete, reloading: " + why)
        if state["incomplete"] >= MAX_INCOMPLETE:
            log("page still incomplete, restarting the browser: " + why)
            Gtk.main_quit()
        else:
            retry_later()

    def on_stuck():
        state["timer"] = 0
        failed = state["failed"]
        incomplete(f"still loading after {LOAD_SECONDS}s, {len(failed)} failed {failed[:1]}")
        return False

    def on_load_failed(_view, _event, _uri, error):
        # A load interrupted by another navigation is not a failure.
        if error.matches(WebKit2.network_error_quark(), WebKit2.NetworkError.CANCELLED):
            return False
        stop_timer()
        if not state["down"]:
            log("dashboard not answering: " + error.message)
        state["down"] = True
        retry_later()
        return True

    def on_resource_failed(resource, error):
        if state["timer"] and not error.matches(
            WebKit2.network_error_quark(), WebKit2.NetworkError.CANCELLED
        ):
            state["failed"].append(f"{resource.get_uri()}: {error.message}")

    # While it starts, the dashboard answers every request, also those for
    # styles, scripts and images, with its "starting" page and status 200.
    def on_resource_finished(resource):
        response = resource.get_response()
        if not state["timer"] or not response:
            return
        uri, status = resource.get_uri(), response.get_status_code()
        if status >= 500:
            state["failed"].append(f"{uri}: HTTP {status}")
        elif response.get_mime_type() == "text/html" and urlsplit(uri).path.endswith(
            (".css", ".js", ".png", ".svg", ".woff2")
        ):
            state["failed"].append(f"{uri}: got a web page instead")

    def on_resource_load_started(_view, resource, _request):
        resource.connect("failed", on_resource_failed)
        resource.connect("finished", on_resource_finished)

    def on_load_changed(_view, event):
        if event == WebKit2.LoadEvent.STARTED:
            stop_timer()
            state["failed"] = []
            state["timer"] = GLib.timeout_add_seconds(LOAD_SECONDS, on_stuck)
        elif event == WebKit2.LoadEvent.FINISHED and state["timer"]:
            stop_timer()
            failed = state["failed"]
            if failed:
                incomplete(f"{len(failed)} failed, first {failed[0]}")
            else:
                log(f"page loaded: {view.get_uri()}")
                state["incomplete"] = 0
                state["down"] = False

    def on_web_process_terminated(_view, reason):
        stop_timer()
        log("browser page process ended: " + reason.value_nick)
        log_memory()
        retry_later()

    # The page process grows about 17 MB an hour on the Pi 4. Ending it runs
    # on_web_process_terminated, which loads the page in a new one.
    def refresh():
        view.terminate_web_process()
        return True

    view.connect("load-failed", on_load_failed)
    view.connect("resource-load-started", on_resource_load_started)
    view.connect("load-changed", on_load_changed)
    view.connect("web-process-terminated", on_web_process_terminated)

    window = Gtk.Window(title="DUMB Star")
    window.add(view)
    window.connect("destroy", Gtk.main_quit)
    # No fullscreen(): asked for before the window is up, it crashes cage
    # 0.2.1, which fills the screen with the window anyway.
    window.set_decorated(False)
    window.show_all()

    log_memory()
    GLib.timeout_add_seconds(3600, log_memory)
    GLib.timeout_add_seconds(REFRESH_SECONDS, refresh)
    view.load_uri(URL)
    Gtk.main()


if __name__ == "__main__":
    main()
