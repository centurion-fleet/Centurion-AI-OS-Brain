//! Plexus tab — the single-screen nervous map of this Brain.
//!
//! One page, served by the same Mission Deck server the Stillpoint tab uses
//! (`127.0.0.1:9120/plexus.html`), rendered in WebKitGTK. Every node on the
//! page is read live from the Brain's bridge — skills on disk, the mission
//! stack, instruments, sessions and the thought stream. Nothing here is
//! synthesised in Rust; this file is the window, not the picture.
//!
//! Two rules learned the hard way on the other deck pages:
//!
//! * **The node server is not up at launch.** It warms two seconds after the
//!   Mission Deck tab is built, on a worker. So a load can legitimately fail on
//!   the first attempt — we retry with backoff and say what is happening rather
//!   than showing an empty white rectangle.
//! * **Say it in the owner's language.** "The map server is starting" is a
//!   sentence he can act on; a WebKit error page is not.

use gtk4 as gtk;
use gtk4::glib;
use gtk4::prelude::*;
use webkit6::prelude::*;
use std::cell::Cell;
use std::rc::Rc;
use std::time::Duration;

const PLEXUS_URL: &str = "http://127.0.0.1:9120/plexus.html";
const MAX_TRIES: u32 = 24;

/// Build the Plexus page: a WebKit view of the living map, with an honest
/// overlay while the local server comes up.
pub fn build() -> gtk::Widget {
    let root = gtk::Box::new(gtk::Orientation::Vertical, 0);
    root.set_hexpand(true);
    root.set_vexpand(true);

    let overlay = gtk::Overlay::new();
    overlay.set_hexpand(true);
    overlay.set_vexpand(true);

    let webview = webkit6::WebView::builder()
        .hexpand(true)
        .vexpand(true)
        .build();

    {
        let settings = webkit6::Settings::new();
        settings.set_enable_developer_extras(cfg!(debug_assertions));
        settings.set_enable_javascript(true);
        webview.set_settings(&settings);
    }

    let veil = gtk::Box::new(gtk::Orientation::Vertical, 10);
    veil.set_halign(gtk::Align::Center);
    veil.set_valign(gtk::Align::Center);
    veil.add_css_class("centurion-mission-deck-host");

    let veil_title = gtk::Label::new(Some("Opening the plexus…"));
    veil_title.add_css_class("title-2");
    let veil_note = gtk::Label::new(Some(
        "Reading every skill, instrument and nerve from this Brain.",
    ));
    veil_note.add_css_class("dim-label");
    veil_note.set_wrap(true);
    veil_note.set_justify(gtk::Justification::Center);
    veil_note.set_max_width_chars(52);
    let retry = gtk::Button::with_label("Try again");
    retry.add_css_class("suggested-action");
    retry.set_halign(gtk::Align::Center);
    let spinner = gtk::Spinner::new();
    spinner.set_size_request(22, 22);
    spinner.start();

    veil.append(&spinner);
    veil.append(&veil_title);
    veil.append(&veil_note);
    veil.append(&retry);

    overlay.set_child(Some(&webview));
    overlay.add_overlay(&veil);

    let tries = Rc::new(Cell::new(0u32));

    // A debug override, so the page can be iterated against a checkout server
    // on another port without touching the installed one.
    let url = std::env::var("CENTURION_PLEXUS_URL")
        .ok()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .unwrap_or_else(|| PLEXUS_URL.to_string());

    let load: Rc<dyn Fn()> = {
        let webview = webview.clone();
        let veil = veil.clone();
        let veil_title = veil_title.clone();
        let veil_note = veil_note.clone();
        let spinner = spinner.clone();
        let retry = retry.clone();
        let url = url.clone();
        Rc::new(move || {
            veil.set_visible(true);
            retry.set_visible(false);
            spinner.set_visible(true);
            spinner.start();
            veil_title.set_label("Opening the plexus…");
            veil_note.set_label("Reading every skill, instrument and nerve from this Brain.");
            webview.load_uri(&url);
        })
    };

    // A failed load is normal for the first second or two: the deck server is
    // warming. Retry quietly, and only start explaining if it stays down.
    {
        let load = load.clone();
        let veil = veil.clone();
        let veil_title = veil_title.clone();
        let veil_note = veil_note.clone();
        let spinner = spinner.clone();
        let retry_btn = retry.clone();
        let tries = tries.clone();
        webview.connect_load_failed(move |_wv, _ev, _uri, err| {
            let n = tries.get() + 1;
            tries.set(n);
            veil.set_visible(true);
            if n >= MAX_TRIES {
                spinner.set_visible(false);
                spinner.stop();
                veil_title.set_label("The map server is not running");
                veil_note.set_label(
                    "Plexus is drawn by the local Mission Deck service on port 9120. \
                     It has not answered. Try again, or open Stillpoint — both use the \
                     same service, so if Stillpoint is also blank the service needs a restart.",
                );
                retry_btn.set_visible(true);
            } else {
                let load = load.clone();
                glib::timeout_add_local(Duration::from_millis(600), move || {
                    load();
                    glib::ControlFlow::Break
                });
            }
            let _ = err;
            false
        });
    }

    {
        let veil = veil.clone();
        let spinner = spinner.clone();
        let tries = tries.clone();
        webview.connect_load_changed(move |_wv, event| {
            if event == webkit6::LoadEvent::Finished {
                tries.set(0);
                spinner.stop();
                veil.set_visible(false);
            }
        });
    }

    {
        let load = load.clone();
        retry.connect_clicked(move |_| {
            tries.set(0);
            load();
        });
    }

    root.append(&overlay);

    // First attempt on idle so the window paints before WebKit starts.
    {
        let load = load.clone();
        glib::timeout_add_local(Duration::from_millis(120), move || {
            load();
            glib::ControlFlow::Break
        });
    }

    root.upcast()
}
