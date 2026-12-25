/**
 * Centurion Projects — Dashboard Plugin
 *
 * Portfolio + project detail with members, checklist, and Kanban deep-link.
 */
(function () {
  "use strict";

  const SDK = window.__CENTURION_PLUGIN_SDK__;
  if (!SDK) return;

  const { React } = SDK;
  const h = React.createElement;
  const { Card, CardContent, CardHeader, CardTitle, Badge, Button, Input, Label, Select, SelectOption } = SDK.components;
  const { useState, useEffect, useCallback } = SDK.hooks;
  const { cn } = SDK.utils;

  const API = "/api/plugins/projects";

  function fetchJSON(path, opts) {
    return SDK.fetchJSON(API + path, opts);
  }

  function ProjectsPage() {
    const [view, setView] = useState("portfolio");
    const [selectedSlug, setSelectedSlug] = useState(null);
    const [portfolio, setPortfolio] = useState(null);
    const [detail, setDetail] = useState(null);
    const [meta, setMeta] = useState(null);
    const [profiles, setProfiles] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState(null);
    const [newTitle, setNewTitle] = useState("");
    const [inviteProfile, setInviteProfile] = useState("");
    const [inviteRole, setInviteRole] = useState("contributor");
    const [inviteToken, setInviteToken] = useState(null);
    const [acceptToken, setAcceptToken] = useState("");

    const loadPortfolio = useCallback(function () {
      setLoading(true);
      setError(null);
      Promise.all([
        fetchJSON("/portfolio"),
        fetchJSON("/meta"),
        fetchJSON("/profiles"),
      ])
        .then(function (res) {
          setPortfolio(res[0]);
          setMeta(res[1]);
          setProfiles((res[2] && res[2].profiles) || []);
          setLoading(false);
        })
        .catch(function (e) {
          setError(String(e));
          setLoading(false);
        });
    }, []);

    const loadDetail = useCallback(function (slug) {
      setLoading(true);
      setError(null);
      fetchJSON("/projects/" + encodeURIComponent(slug))
        .then(function (data) {
          setDetail(data);
          setLoading(false);
        })
        .catch(function (e) {
          setError(String(e));
          setLoading(false);
        });
    }, []);

    useEffect(function () {
      if (view === "portfolio") loadPortfolio();
    }, [view, loadPortfolio]);

    useEffect(function () {
      if (view === "detail" && selectedSlug) loadDetail(selectedSlug);
    }, [view, selectedSlug, loadDetail]);

    function openProject(slug) {
      setSelectedSlug(slug);
      setView("detail");
      setInviteToken(null);
    }

    function openKanban(slug) {
      window.location.href = "/kanban?board=" + encodeURIComponent(slug);
    }

    function createProject() {
      if (!newTitle.trim()) return;
      fetchJSON("/projects", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: newTitle.trim() }),
      })
        .then(function (p) {
          setNewTitle("");
          openProject(p.slug);
        })
        .catch(function (e) { setError(String(e)); });
    }

    function sendInvite() {
      if (!selectedSlug || !inviteProfile) return;
      fetchJSON("/projects/" + encodeURIComponent(selectedSlug) + "/invite", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile: inviteProfile, role: inviteRole }),
      })
        .then(function (res) { setInviteToken(res); })
        .catch(function (e) { setError(String(e)); });
    }

    function acceptInvite() {
      if (!acceptToken.trim()) return;
      fetchJSON("/invites/" + encodeURIComponent(acceptToken.trim().toUpperCase()) + "/accept", {
        method: "POST",
      })
        .then(function (p) {
          setAcceptToken("");
          openProject(p.slug);
        })
        .catch(function (e) { setError(String(e)); });
    }

    function revokeMember(profileName) {
      if (!selectedSlug) return;
      fetchJSON("/projects/" + encodeURIComponent(selectedSlug) + "/members/" + encodeURIComponent(profileName), {
        method: "DELETE",
      })
        .then(function () { loadDetail(selectedSlug); })
        .catch(function (e) { setError(String(e)); });
    }

    function toggleChecklist(key, checked) {
      if (!selectedSlug || !detail) return;
      var updates = {};
      updates[key] = checked;
      fetchJSON("/projects/" + encodeURIComponent(selectedSlug) + "/checklist", {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ updates: updates }),
      })
        .then(function () { loadDetail(selectedSlug); })
        .catch(function (e) { setError(String(e)); });
    }

    if (loading && !portfolio && !detail) {
      return h("div", { className: "projects-plugin p-4" }, "Loading projects…");
    }

    if (view === "detail" && detail) {
      var proj = detail.project;
      var checklist = (meta && meta.checklist) || [];
      var isOwner = detail.members.some(function (m) {
        return m.profile === (meta && meta.active_profile) && m.role === "owner";
      });

      return h("div", { className: "projects-plugin p-4 space-y-4" },
        h("div", { className: "projects-header" },
          h("div", null,
            h(Button, { variant: "ghost", onClick: function () { setView("portfolio"); setDetail(null); } }, "← Portfolio"),
            h("h2", { className: "text-xl font-semibold mt-2" }, proj.title),
            h("p", { className: "text-sm text-muted-foreground" }, proj.purpose || "No description"),
            h("div", { className: "flex gap-2 mt-2" },
              h(Badge, null, proj.status),
              h("span", { className: "text-xs text-muted-foreground" }, "board: " + proj.kanban_board_slug)
            )
          ),
          h(Button, { onClick: function () { openKanban(proj.kanban_board_slug); } }, "Open Kanban board")
        ),
        error ? h("p", { className: "text-destructive text-sm" }, error) : null,
        h("div", { className: "grid gap-4 lg:grid-cols-2" },
          h(Card, null,
            h(CardHeader, null, h(CardTitle, null, "Members")),
            h(CardContent, null,
              detail.members.map(function (m) {
                return h("div", { key: m.profile, className: "member-row" },
                  h("span", null, m.profile, " ", h(Badge, { variant: "outline" }, m.role)),
                  isOwner && m.role !== "owner"
                    ? h(Button, { variant: "ghost", size: "sm", onClick: function () { revokeMember(m.profile); } }, "Revoke")
                    : null
                );
              }),
              isOwner ? h("div", { className: "invite-box space-y-2" },
                h(Label, null, "Invite profile"),
                h(Select, {
                  value: inviteProfile,
                  onValueChange: setInviteProfile,
                },
                  h(SelectOption, { value: "" }, "Select profile…"),
                  profiles.map(function (p) {
                    return h(SelectOption, { key: p.name, value: p.name }, p.name);
                  })
                ),
                h(Select, { value: inviteRole, onValueChange: setInviteRole },
                  h(SelectOption, { value: "contributor" }, "Contributor"),
                  h(SelectOption, { value: "viewer" }, "Viewer")
                ),
                h(Button, { onClick: sendInvite, disabled: !inviteProfile }, "Create invite"),
                inviteToken ? h("p", { className: "text-xs font-mono mt-2" },
                  "Token: ", inviteToken.token, " — run: ", inviteToken.accept_command
                ) : null
              ) : null
            )
          ),
          h(Card, null,
            h(CardHeader, null, h(CardTitle, null, "Readiness checklist")),
            h(CardContent, null,
              checklist.map(function (item) {
                return h("label", { key: item.key, className: "checklist-row" },
                  h("input", {
                    type: "checkbox",
                    checked: !!proj[item.key],
                    onChange: function (e) { toggleChecklist(item.key, e.target.checked); },
                  }),
                  h("span", null, item.label)
                );
              })
            )
          )
        ),
        h(Card, null,
          h(CardHeader, null, h(CardTitle, null, "Recent activity")),
          h(CardContent, null,
            (detail.events || []).length === 0
              ? h("p", { className: "text-sm text-muted-foreground" }, "No events yet.")
              : detail.events.map(function (ev) {
                  return h("div", { key: ev.id, className: "text-xs py-1" },
                    ev.action, " — ", ev.actor_profile
                  );
                })
          )
        )
      );
    }

    var allProjects = [];
    if (portfolio) {
      (portfolio.standalone_projects || []).forEach(function (p) { allProjects.push(p); });
      (portfolio.programs || []).forEach(function (g) {
        (g.projects || []).forEach(function (p) { allProjects.push(p); });
      });
    }

    return h("div", { className: "projects-plugin p-4 space-y-4" },
      h("div", { className: "projects-header" },
        h("div", null,
          h("p", { className: "text-xs uppercase tracking-wider text-muted-foreground mb-1" }, "Portfolio"),
          h("h2", { className: "text-xl font-semibold" }, "Projects"),
          h("p", { className: "text-sm text-muted-foreground" },
            "Active profile: ", (meta && meta.active_profile) || "default"
          )
        ),
        h("div", { className: "flex gap-2 items-end" },
          h("div", null,
            h(Label, null, "New project"),
            h(Input, {
              value: newTitle,
              placeholder: "Project title",
              onChange: function (e) { setNewTitle(e.target.value); },
              onKeyDown: function (e) { if (e.key === "Enter") createProject(); },
            })
          ),
          h(Button, { onClick: createProject }, "Create")
        )
      ),
      error ? h("p", { className: "text-destructive text-sm" }, error) : null,
      h(Card, null,
        h(CardHeader, null, h(CardTitle, null, "Accept invite")),
        h(CardContent, { className: "flex gap-2" },
          h(Input, {
            value: acceptToken,
            placeholder: "8-char invite token",
            onChange: function (e) { setAcceptToken(e.target.value); },
          }),
          h(Button, { onClick: acceptInvite }, "Accept")
        )
      ),
      h("div", { className: "projects-grid" },
        allProjects.length === 0
          ? h("p", { className: "text-muted-foreground" }, "No projects yet. Create one above.")
          : allProjects.map(function (p) {
              return h(Card, {
                key: p.id,
                className: "cursor-pointer hover:border-primary/50",
                onClick: function () { openProject(p.slug); },
              },
                h(CardHeader, null,
                  h(CardTitle, { className: "text-base" }, p.title),
                  h("p", { className: "text-sm text-muted-foreground" }, p.slug)
                ),
                h(CardContent, null,
                  h(Badge, null, p.status),
                  h(Button, {
                    variant: "outline",
                    size: "sm",
                    className: "mt-2",
                    onClick: function (e) {
                      e.stopPropagation();
                      openKanban(p.kanban_board_slug);
                    },
                  }, "Open board")
                )
              );
            })
      )
    );
  }

  window.__CENTURION_PLUGINS__.register("projects", ProjectsPage);
})();
