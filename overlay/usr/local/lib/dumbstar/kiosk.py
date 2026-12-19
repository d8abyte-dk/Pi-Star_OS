#!/usr/bin/env python3
"""DUMB Star kiosk: one full-screen WebKitGTK window on the Pi-Star dashboard.

Run inside cage by kiosk-session. Keyboard and mouse work as in any
browser window; there is no address bar, so it stays on the dashboard.
While the dashboard is not answering yet (early in boot), it retries.
"""

import os

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
from gi.repository import GLib, Gtk, WebKit2  # noqa: E402

URL = os.environ.get("KIOSK_URL", "https://localhost/")
RETRY_SECONDS = 5
SOFTWARE = os.environ.get("KIOSK_SOFTWARE") == "1"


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

    pending = {"retry": False}

    def reload():
        pending["retry"] = False
        view.load_uri(URL)
        return False

    def retry_later():
        if not pending["retry"]:
            pending["retry"] = True
            GLib.timeout_add_seconds(RETRY_SECONDS, reload)

    def on_load_failed(_view, _event, _uri, error):
        # A load interrupted by another navigation is not a failure.
        if error.matches(WebKit2.network_error_quark(), WebKit2.NetworkError.CANCELLED):
            return False
        retry_later()
        return True

    # The page can arrive while its styles, scripts or images do not (the
    # dashboard restarting under it): it would stay half-drawn, so load it again.
    incomplete = {"page": False}

    def on_resource_failed(_resource, error):
        if not error.matches(
            WebKit2.network_error_quark(), WebKit2.NetworkError.CANCELLED
        ):
            incomplete["page"] = True

    def on_resource_load_started(_view, resource, _request):
        resource.connect("failed", on_resource_failed)

    def on_load_changed(_view, event):
        if event == WebKit2.LoadEvent.STARTED:
            incomplete["page"] = False
        elif event == WebKit2.LoadEvent.FINISHED and incomplete["page"]:
            retry_later()

    def on_web_process_terminated(_view, _reason):
        retry_later()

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

    view.load_uri(URL)
    Gtk.main()


if __name__ == "__main__":
    main()
