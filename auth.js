/* Optional Google sign-in + per-account data sync.
 *
 * The app works fully as a GUEST (data lives in this browser's localStorage).
 * A small sign-in control sits in the top-right corner: sign in with Google and
 * your goals/tasks/experience are stored privately under your account on the
 * server, so they follow you across devices and stay separate from other people.
 * Signing out returns to guest mode. Include this FIRST on every page:
 *     <script src="auth.js"></script>
 *
 * SETUP (only needed for the sign-in option; guest mode works without it):
 * paste your Google OAuth Web Client ID below, add http://localhost:8000 and
 * http://127.0.0.1:8000 as Authorized JavaScript origins in Google Cloud, and
 * start the server with the same id:  GOOGLE_CLIENT_ID=... python3 -m src.server
 */
(function () {
  var CLIENT_ID = "910458235447-36ljljup4fscd0q3m02o6aqou5ake9ph.apps.googleusercontent.com";

  // App-data keys that belong to the user (synced when signed in). API keys stay local.
  var KEYS = ["goals_pool_db", "experience_profile", "daily_tasks", "daily_hours",
              "daily_date", "daily_chat", "goal_chat_layout", "user_level"];
  var TOKEN_KEY = "g_id_token", EMAIL_KEY = "g_email";
  var configured = CLIENT_ID.indexOf("YOUR_GOOGLE_CLIENT_ID") !== 0;
  var authedReady = false;

  function token() { return localStorage.getItem(TOKEN_KEY); }
  function jwtPayload(t) {
    try { return JSON.parse(atob(((t || "").split(".")[1] || "").replace(/-/g, "+").replace(/_/g, "/"))); }
    catch (e) { return null; }
  }
  function tokenValid() {
    var p = jwtPayload(token());
    return !!(p && p.exp && p.exp * 1000 > Date.now() + 30000);
  }
  function signedIn() { return tokenValid(); }

  // --- any app write to a tracked key schedules a push (only matters when signed in) ---
  var _setItem = localStorage.setItem.bind(localStorage);
  localStorage.setItem = function (k, v) {
    _setItem(k, v);
    if (authedReady && KEYS.indexOf(k) >= 0) schedulePush();
  };
  var pushTimer = null;
  function schedulePush() { clearTimeout(pushTimer); pushTimer = setTimeout(push, 800); }
  function _getRaw(k) { return localStorage.getItem(k); }
  function collect() { var o = {}; KEYS.forEach(function (k) { var v = _getRaw(k); if (v !== null) o[k] = v; }); return o; }
  function push() {
    if (!tokenValid()) return;
    fetch("/state", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token: token(), data: collect() }) }).catch(function () {});
  }
  function pushBeacon() {
    if (!tokenValid()) return;
    try { navigator.sendBeacon("/state",
      new Blob([JSON.stringify({ token: token(), data: collect() })], { type: "application/json" })); } catch (e) {}
  }

  // --- pull account data into localStorage ---
  function writeData(data) {
    var changed = false;
    KEYS.forEach(function (k) {
      if (!data || data[k] === undefined) return;
      if (_getRaw(k) !== data[k]) { _setItem(k, data[k]); changed = true; }
    });
    return changed;
  }
  function accountHasData(data) {
    return !!(data && KEYS.some(function (k) {
      var v = data[k];
      return v !== undefined && v !== null && v !== "" && v !== "[]" && v !== "{}";
    }));
  }
  function pull(cb) {
    fetch("/state?token=" + encodeURIComponent(token()))
      .then(function (r) { if (r.status === 401) throw new Error("unauth"); return r.json(); })
      .then(function (j) { cb(j && j.data ? j.data : {}); })
      .catch(function () { cb(null); });
  }
  function startSync() {
    if (authedReady) return;
    authedReady = true;
    window.addEventListener("pagehide", pushBeacon);
    document.addEventListener("visibilitychange", function () { if (document.hidden) push(); });
  }

  // --- corner sign-in / account widget ---
  function widgetEl() {
    var w = document.getElementById("auth-widget");
    if (w) return w;
    w = document.createElement("div");
    w.id = "auth-widget";
    w.style.cssText = "position:fixed;top:12px;right:16px;z-index:9000;display:flex;align-items:center;gap:0.5rem;" +
      "font-family:Inter,Arial,sans-serif;font-size:0.8rem;color:#f3f4f6;";
    document.body.appendChild(w);
    return w;
  }
  function escapeHtml(s) { return String(s).replace(/[&<>"]/g, function (c) { return ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]; }); }
  function renderWidget() {
    var w = widgetEl();
    if (signedIn()) {
      var email = localStorage.getItem(EMAIL_KEY) || "Account";
      w.innerHTML =
        '<span style="background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.35);color:#6ee7b7;' +
        'padding:0.3rem 0.7rem;border-radius:999px;font-weight:600;">✓ ' + escapeHtml(email) + '</span>' +
        '<button id="auth-signout" style="background:rgba(255,255,255,0.05);border:1px solid rgba(255,255,255,0.12);' +
        'color:#fca5a5;padding:0.3rem 0.7rem;border-radius:999px;font-family:inherit;font-weight:600;cursor:pointer;">Sign out</button>';
      w.querySelector("#auth-signout").onclick = window.AuthGate.signOut;
    } else if (configured) {
      w.innerHTML = '<span style="color:#9ca3af;">Guest</span><div id="gbtn"></div>';
      renderGoogleButton();
    } else {
      w.innerHTML = '<span style="color:#9ca3af;" title="Set your Google OAuth Client ID in auth.js to enable sign-in.">Guest</span>';
    }
  }

  var gisInited = false;
  function ensureGisInit() {
    if (gisInited) return true;
    if (!(window.google && google.accounts && google.accounts.id)) return false;
    google.accounts.id.initialize({ client_id: CLIENT_ID, callback: onCredential, auto_select: false });
    gisInited = true;
    return true;
  }
  // Render Google's official "Sign in with Google" button into `host`.
  function mountButton(host, opts) {
    if (!host) return;
    if (!configured) {
      host.innerHTML = '<span style="color:#9ca3af;font-size:0.85rem;">Set your Google OAuth Client ID in auth.js to enable sign-in.</span>';
      return;
    }
    if (!ensureGisInit()) { setTimeout(function () { mountButton(host, opts); }, 250); return; }
    host.innerHTML = "";
    google.accounts.id.renderButton(host, opts || { theme: "filled_blue", size: "large", shape: "pill", text: "signin_with" });
  }
  function renderGoogleButton() {
    mountButton(document.getElementById("gbtn"), { theme: "filled_blue", size: "medium", shape: "pill", text: "signin_with" });
  }

  function onCredential(resp) {
    _setItem(TOKEN_KEY, resp.credential);
    var p = jwtPayload(resp.credential);
    if (p && p.email) _setItem(EMAIL_KEY, p.email);
    pull(function (data) {
      if (data === null) { localStorage.removeItem(TOKEN_KEY); alert("Sign-in failed or the server rejected the token. Check the Client ID."); return; }
      if (accountHasData(data)) {
        // Returning user: load the account's data (replace whatever's local).
        KEYS.forEach(function (k) { localStorage.removeItem(k); });
        writeData(data);
      }
      // else: new/empty account — keep the current guest data and adopt it below.
      startSync();
      push();               // upload current state so the account reflects what's on screen
      location.reload();    // re-render with the account's data
    });
  }

  function loadGis() {
    if (!configured || document.querySelector('script[src*="gsi/client"]')) return;
    var s = document.createElement("script");
    s.src = "https://accounts.google.com/gsi/client"; s.async = true; s.defer = true;
    document.head.appendChild(s);
  }

  window.AuthGate = {
    signedIn: signedIn,
    configured: function () { return configured; },
    mountButton: mountButton,
    email: function () { return localStorage.getItem(EMAIL_KEY); },
    signOut: function () {
      // Drop back to guest mode; clear account data locally (it's safe on the server).
      localStorage.removeItem(TOKEN_KEY); localStorage.removeItem(EMAIL_KEY);
      KEYS.forEach(function (k) { localStorage.removeItem(k); });
      location.reload();
    }
  };

  function boot() {
    loadGis();
    if (signedIn()) {
      // Reconcile local cache with the account; reload only if the server had newer data.
      pull(function (data) {
        if (data === null) { startSync(); renderWidget(); return; }  // offline: keep working
        var changed = writeData(data);
        startSync();
        renderWidget();
        if (changed) location.reload();
      });
    } else {
      localStorage.removeItem(TOKEN_KEY);   // clear any stale/expired token; keep guest data
    }
    renderWidget();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
  else boot();
})();
