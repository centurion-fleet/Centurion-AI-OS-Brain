//! Skills tab — what this Brain has learned to do.
//!
//! One bridge call (`skills_catalogue`) brings back every skill on this Brain
//! with its text. The tab is the owner's view of his own library: the count at
//! the top, the skills grouped by category on the left, the skill itself on the
//! right — selectable, and copyable in one click so it can be pasted anywhere.
//!
//! Content is fetched once and cached. Re-reading 300 skills costs a second or
//! two, so it happens on first open and on demand, never on every click.

use std::cell::{Cell, RefCell};
use std::rc::Rc;

use adw::prelude::*;
use gio;
use gtk4 as gtk;
use libadwaita as adw;
use serde_json::Value;

use crate::bridge_actions::{run_bridge_action_result, run_bridge_async};

#[derive(Clone)]
struct Skill {
    name: String,
    description: String,
    category: String,
    source: String,
    trusted: bool,
    path: String,
    bytes: u64,
    lines: u64,
    linked: Vec<String>,
    truncated: bool,
    content: String,
}

struct Catalogue {
    skills: Vec<Skill>,
    categories: usize,
    total_bytes: u64,
    self_built: usize,
}

#[derive(Clone)]
pub struct SkillsHandle {
    ensure_loaded: Rc<dyn Fn()>,
}

impl SkillsHandle {
    /// Load on first visit; a no-op once the catalogue is in memory.
    pub fn ensure_loaded(&self) {
        (self.ensure_loaded)();
    }
}

fn group_thousands(value: u64) -> String {
    let digits = value.to_string();
    let mut out = String::with_capacity(digits.len() + digits.len() / 3);
    for (idx, ch) in digits.chars().enumerate() {
        if idx > 0 && (digits.len() - idx) % 3 == 0 {
            out.push(',');
        }
        out.push(ch);
    }
    out
}

fn human_size(bytes: u64) -> String {
    if bytes >= 1_048_576 {
        format!("{:.1} MB", bytes as f64 / 1_048_576.0)
    } else {
        format!("{} KB", (bytes as f64 / 1024.0).round() as u64)
    }
}

fn as_u64(value: Option<&Value>) -> u64 {
    value.and_then(Value::as_u64).unwrap_or(0)
}

fn parse_catalogue(payload: &Value) -> Catalogue {
    let mut skills = Vec::new();
    if let Some(rows) = payload.get("skills").and_then(Value::as_array) {
        for row in rows {
            let text = |key: &str| {
                row.get(key)
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_owned()
            };
            let name = text("name");
            if name.is_empty() {
                continue;
            }
            skills.push(Skill {
                description: text("description"),
                category: {
                    let category = text("category");
                    if category.is_empty() {
                        "uncategorised".to_owned()
                    } else {
                        category
                    }
                },
                source: text("source"),
                trusted: row.get("trusted").and_then(Value::as_bool).unwrap_or(false),
                path: text("path"),
                bytes: as_u64(row.get("bytes")),
                lines: as_u64(row.get("lines")),
                linked: row
                    .get("linked_files")
                    .and_then(Value::as_array)
                    .map(|files| {
                        files
                            .iter()
                            .filter_map(|f| f.as_str().map(str::to_owned))
                            .collect()
                    })
                    .unwrap_or_default(),
                truncated: row
                    .get("truncated")
                    .and_then(Value::as_bool)
                    .unwrap_or(false),
                content: text("content"),
                name,
            });
        }
    }
    Catalogue {
        skills,
        categories: as_u64(payload.get("category_count")) as usize,
        total_bytes: as_u64(payload.get("total_bytes")),
        self_built: as_u64(payload.get("self_built")) as usize,
    }
}

fn empty_detail_box() -> gtk::Box {
    let holder = gtk::Box::new(gtk::Orientation::Vertical, 8);
    holder.set_valign(gtk::Align::Center);
    holder.set_halign(gtk::Align::Center);
    holder.set_vexpand(true);
    holder.append(
        &gtk::Label::builder()
            .label("Select a skill")
            .css_classes(["title-4"])
            .build(),
    );
    holder.append(
        &gtk::Label::builder()
            .label("Pick one on the left to read it, or copy it and paste it anywhere.")
            .css_classes(["dim-label", "caption"])
            .wrap(true)
            .justify(gtk::Justification::Center)
            .build(),
    );
    holder
}

/// Build the Skills tab.
pub fn build() -> (gtk::Box, SkillsHandle) {
    let root = gtk::Box::new(gtk::Orientation::Vertical, 0);
    root.set_vexpand(true);
    root.set_hexpand(true);

    // ── Header ────────────────────────────────────────────────────────
    let header = gtk::Box::new(gtk::Orientation::Horizontal, 10);
    header.set_margin_top(14);
    header.set_margin_bottom(6);
    header.set_margin_start(16);
    header.set_margin_end(16);
    header.append(
        &gtk::Label::builder()
            .label("Skills")
            .css_classes(["title-2"])
            .halign(gtk::Align::Start)
            .build(),
    );
    let summary = gtk::Label::builder()
        .label("Reading this Brain…")
        .css_classes(["dim-label", "caption"])
        .hexpand(true)
        .halign(gtk::Align::Start)
        .build();
    header.append(&summary);
    let refresh_button = gtk::Button::with_label("Refresh");
    refresh_button.add_css_class("flat");
    refresh_button.set_valign(gtk::Align::Center);
    refresh_button.set_tooltip_text(Some("Re-read every SKILL.md on this Brain."));
    header.append(&refresh_button);
    root.append(&header);

    // ── Split view ────────────────────────────────────────────────────
    let paned = gtk::Paned::new(gtk::Orientation::Horizontal);
    paned.set_vexpand(true);
    paned.set_hexpand(true);
    paned.set_wide_handle(true);
    paned.set_resize_start_child(false);
    paned.set_shrink_start_child(false);
    paned.set_resize_end_child(true);
    paned.set_shrink_end_child(false);
    paned.set_position(340);

    let left = gtk::Box::new(gtk::Orientation::Vertical, 6);
    left.set_margin_start(10);
    left.set_margin_end(6);
    left.set_margin_bottom(10);

    let search = gtk::SearchEntry::builder()
        .placeholder_text("Search skills and categories…")
        .hexpand(true)
        .build();
    search.set_margin_top(4);
    left.append(&search);

    let list = gtk::ListBox::builder()
        .selection_mode(gtk::SelectionMode::Single)
        .build();
    list.add_css_class("centurion-skills-list");
    let list_scroll = gtk::ScrolledWindow::builder()
        .vexpand(true)
        .hexpand(true)
        .hscrollbar_policy(gtk::PolicyType::Never)
        .build();
    list_scroll.set_child(Some(&list));
    left.append(&list_scroll);
    paned.set_start_child(Some(&left));

    let right = gtk::Box::new(gtk::Orientation::Vertical, 8);
    right.set_margin_start(10);
    right.set_margin_end(14);
    right.set_margin_top(4);
    right.set_margin_bottom(12);

    let title = gtk::Label::builder()
        .label("")
        .css_classes(["title-3"])
        .selectable(false)
        .xalign(0.0)
        .wrap(true)
        .visible(false)
        .build();
    right.append(&title);

    let meta = gtk::Label::builder()
        .label("")
        .css_classes(["dim-label", "caption"])
        .xalign(0.0)
        .selectable(true)
        .wrap(true)
        .visible(false)
        .build();
    right.append(&meta);

    let description = gtk::Label::builder()
        .label("")
        .css_classes(["dim-label"])
        .xalign(0.0)
        .wrap(true)
        .visible(false)
        .build();
    right.append(&description);

    let toolbar = gtk::Box::new(gtk::Orientation::Horizontal, 8);
    let copy_text_button = gtk::Button::with_label("Copy skill text");
    copy_text_button.add_css_class("suggested-action");
    copy_text_button.set_sensitive(false);
    let copy_path_button = gtk::Button::with_label("Copy file path");
    copy_path_button.add_css_class("flat");
    copy_path_button.set_sensitive(false);
    let copied = gtk::Label::builder()
        .label("")
        .css_classes(["dim-label", "caption"])
        .hexpand(true)
        .xalign(0.0)
        .ellipsize(gtk::pango::EllipsizeMode::End)
        .build();
    toolbar.append(&copy_text_button);
    toolbar.append(&copy_path_button);
    toolbar.append(&copied);
    right.append(&toolbar);

    let buffer = gtk::TextBuffer::new(None);
    let body = gtk::TextView::builder()
        .buffer(&buffer)
        .editable(false)
        .cursor_visible(false)
        .monospace(true)
        .wrap_mode(gtk::WrapMode::WordChar)
        .top_margin(10)
        .bottom_margin(10)
        .left_margin(12)
        .right_margin(12)
        .build();
    body.add_css_class("centurion-skills-body");
    let body_scroll = gtk::ScrolledWindow::builder()
        .vexpand(true)
        .hexpand(true)
        .hscrollbar_policy(gtk::PolicyType::Never)
        .build();
    body_scroll.set_child(Some(&body));
    body_scroll.set_visible(false);
    right.append(&body_scroll);

    let placeholder = empty_detail_box();
    right.append(&placeholder);
    paned.set_end_child(Some(&right));
    root.append(&paned);

    // ── State ─────────────────────────────────────────────────────────
    let catalogue: Rc<RefCell<Rc<Catalogue>>> = Rc::new(RefCell::new(Rc::new(Catalogue {
        skills: Vec::new(),
        categories: 0,
        total_bytes: 0,
        self_built: 0,
    })));
    let loaded = Rc::new(Cell::new(false));
    let loading = Rc::new(Cell::new(false));
    // List position → index into `catalogue.skills` (None for category headers).
    let row_map: Rc<RefCell<Vec<Option<usize>>>> = Rc::new(RefCell::new(Vec::new()));
    let selected: Rc<Cell<usize>> = Rc::new(Cell::new(usize::MAX));

    let show_skill: Rc<dyn Fn(usize)> = Rc::new({
        let catalogue = catalogue.clone();
        let title = title.clone();
        let meta = meta.clone();
        let description = description.clone();
        let buffer = buffer.clone();
        let body_scroll = body_scroll.clone();
        let placeholder = placeholder.clone();
        let copy_text_button = copy_text_button.clone();
        let copy_path_button = copy_path_button.clone();
        let copied = copied.clone();
        let selected = selected.clone();
        move |index: usize| {
            let cat = catalogue.borrow().clone();
            let Some(skill) = cat.skills.get(index) else {
                return;
            };
            selected.set(index);
            title.set_label(&skill.name);
            title.set_visible(true);
            let trust = if skill.trusted {
                "this Brain's own".to_owned()
            } else {
                format!("bundled with the Brain ({})", skill.source)
            };
            let mut meta_line = format!(
                "{} · {} · {} lines · {}",
                skill.category,
                trust,
                group_thousands(skill.lines),
                human_size(skill.bytes)
            );
            if skill.truncated {
                meta_line.push_str(" · shown truncated");
            }
            if !skill.linked.is_empty() {
                meta_line.push_str(&format!(" · {} linked files", skill.linked.len()));
            }
            meta.set_label(&meta_line);
            meta.set_visible(true);
            description.set_label(&skill.description);
            description.set_visible(!skill.description.is_empty());
            buffer.set_text(&skill.content);
            body_scroll.set_visible(true);
            body_scroll.vadjustment().set_value(0.0);
            placeholder.set_visible(false);
            copy_text_button.set_sensitive(true);
            copy_path_button.set_sensitive(true);
            copied.set_label(&skill.path);
        }
    });

    let render_list: Rc<dyn Fn(&str)> = Rc::new({
        let catalogue = catalogue.clone();
        let list = list.clone();
        let row_map = row_map.clone();
        let selected = selected.clone();
        move |query: &str| {
            while let Some(child) = list.first_child() {
                list.remove(&child);
            }
            row_map.borrow_mut().clear();
            let cat = catalogue.borrow().clone();
            let needle = query.trim().to_lowercase();
            let mut current_category: Option<String> = None;
            let mut shown = 0usize;
            for (index, skill) in cat.skills.iter().enumerate() {
                let matches = needle.is_empty()
                    || skill.name.contains(&needle)
                    || skill.category.to_lowercase().contains(&needle)
                    || skill.description.to_lowercase().contains(&needle);
                if !matches {
                    continue;
                }
                if current_category.as_deref() != Some(skill.category.as_str()) {
                    let heading = gtk::Label::builder()
                        .label(&skill.category)
                        .css_classes(["centurion-skills-group"])
                        .xalign(0.0)
                        .build();
                    let row = gtk::ListBoxRow::new();
                    row.set_activatable(false);
                    row.set_selectable(false);
                    row.set_child(Some(&heading));
                    list.append(&row);
                    row_map.borrow_mut().push(None);
                    current_category = Some(skill.category.clone());
                }
                let row = gtk::ListBoxRow::new();
                let cell = gtk::Box::new(gtk::Orientation::Vertical, 2);
                cell.add_css_class("centurion-skills-row");
                cell.append(
                    &gtk::Label::builder()
                        .label(&skill.name)
                        .css_classes(["centurion-skills-row-name"])
                        .xalign(0.0)
                        .ellipsize(gtk::pango::EllipsizeMode::End)
                        .build(),
                );
                cell.append(
                    &gtk::Label::builder()
                        .label(&skill.description)
                        .css_classes(["centurion-skills-row-desc"])
                        .xalign(0.0)
                        .ellipsize(gtk::pango::EllipsizeMode::End)
                        .build(),
                );
                row.set_child(Some(&cell));
                row.set_tooltip_text(Some(&skill.path));
                list.append(&row);
                row_map.borrow_mut().push(Some(index));
                shown += 1;
            }
            if shown == 0 && !needle.is_empty() {
                let heading = gtk::Label::builder()
                    .label("No skill matches that.")
                    .css_classes(["dim-label", "caption"])
                    .xalign(0.0)
                    .build();
                let row = gtk::ListBoxRow::new();
                row.set_activatable(false);
                row.set_selectable(false);
                row.set_child(Some(&heading));
                list.append(&row);
                row_map.borrow_mut().push(None);
            }
            // Keep the current skill highlighted if it survived the filter.
            if selected.get() != usize::MAX {
                let map = row_map.borrow();
                if let Some(pos) = map.iter().position(|e| *e == Some(selected.get())) {
                    if let Some(row) = list.row_at_index(pos as i32) {
                        list.select_row(Some(&row));
                    }
                }
            }
        }
    });

    {
        let list = list.clone();
        let row_map = row_map.clone();
        let show_skill = show_skill.clone();
        list.connect_row_selected(move |_list, row| {
            let Some(row) = row else { return };
            let pos = row.index();
            if pos < 0 {
                return;
            }
            let target = row_map.borrow().get(pos as usize).copied().flatten();
            if let Some(index) = target {
                show_skill(index);
            }
        });
    }

    {
        let render_list = render_list.clone();
        search.connect_search_changed(move |entry| {
            render_list(&entry.text());
        });
    }

    // ── Copy ──────────────────────────────────────────────────────────
    {
        let catalogue = catalogue.clone();
        let selected = selected.clone();
        let copied = copied.clone();
        copy_text_button.connect_clicked(move |btn| {
            let index = selected.get();
            if index == usize::MAX {
                return;
            }
            let cat = catalogue.borrow().clone();
            let Some(skill) = cat.skills.get(index) else {
                return;
            };
            let text = skill.content.clone();
            let chars = text.chars().count();
            btn.clipboard().set_text(&text);
            copied.set_label(&format!(
                "Copied {} characters of {} — paste it anywhere.",
                group_thousands(chars as u64),
                skill.name
            ));
            let copied = copied.clone();
            let original = skill.path.clone();
            gtk::glib::timeout_add_seconds_local(3, move || {
                copied.set_label(&original);
                gtk::glib::ControlFlow::Break
            });
        });
    }
    {
        let catalogue = catalogue.clone();
        let selected = selected.clone();
        let copied = copied.clone();
        copy_path_button.connect_clicked(move |btn| {
            let index = selected.get();
            if index == usize::MAX {
                return;
            }
            let cat = catalogue.borrow().clone();
            let Some(skill) = cat.skills.get(index) else {
                return;
            };
            let path = skill.path.clone();
            btn.clipboard().set_text(&path);
            copied.set_label(&format!("Copied the path to {} — {}", skill.name, path));
        });
    }

    // ── Loading ───────────────────────────────────────────────────────
    let load: Rc<dyn Fn(bool)> = Rc::new({
        let catalogue = catalogue.clone();
        let loaded = loaded.clone();
        let loading = loading.clone();
        let summary = summary.clone();
        let render_list = render_list.clone();
        let placeholder = placeholder.clone();
        move |force: bool| {
            if (loaded.get() && !force) || loading.get() {
                return;
            }
            loading.set(true);
            summary.set_label(if force {
                "Re-reading every skill on this Brain…"
            } else {
                "Reading this Brain's skills…"
            });
            let catalogue_apply = catalogue.clone();
            let loaded_apply = loaded.clone();
            let loading_apply = loading.clone();
            let summary_apply = summary.clone();
            let render_apply = render_list.clone();
            let placeholder_apply = placeholder.clone();
            run_bridge_async(
                || run_bridge_action_result("skills_catalogue", serde_json::json!({})),
                move |result: Result<Value, String>| {
                    loading_apply.set(false);
                    match result {
                        Ok(payload) if payload.get("ok").and_then(Value::as_bool) == Some(true) => {
                            let parsed = parse_catalogue(&payload);
                            let count = parsed.skills.len();
                            let categories = parsed.categories;
                            let bytes = parsed.total_bytes;
                            let trusted = parsed.self_built;
                            *catalogue_apply.borrow_mut() = Rc::new(parsed);
                            loaded_apply.set(true);
                            summary_apply.set_label(&format!(
                                "{} skills · {} categories · {} of instruction · {} built by this Brain",
                                group_thousands(count as u64),
                                categories,
                                human_size(bytes),
                                group_thousands(trusted as u64),
                            ));
                            render_apply("");
                            placeholder_apply.set_visible(true);
                        }
                        Ok(payload) => {
                            let message = payload
                                .get("message")
                                .or_else(|| payload.get("error"))
                                .and_then(Value::as_str)
                                .unwrap_or("the bridge refused the request");
                            summary_apply.set_label(&format!("Could not read skills: {message}"));
                        }
                        Err(error) => {
                            summary_apply.set_label(&format!("Could not read skills: {error}"));
                        }
                    }
                },
            );
        }
    });

    {
        let load = load.clone();
        refresh_button.connect_clicked(move |_| load(true));
    }
    // First fill happens when the tab is first opened, so app start stays quiet.
    let ensure_loaded = {
        let load = load.clone();
        Rc::new(move || load(false))
    };

    (root, SkillsHandle { ensure_loaded })
}
