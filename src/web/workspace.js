"use strict";
(() => {
    const meta = document.querySelector('meta[name="iozo-context"]');
    if (!meta) return;
    let revoked = false;
    const token = meta.content;
    function revoke() {
        if (revoked) return;
        revoked = true;
        window.dispatchEvent(new Event("iozo-context-clear"));
        document.body.hidden = true;
        location.replace("/");
    }
    async function valid() {
        if (revoked) return false;
        try {
            const response = await fetch("/workspace/status", {
                headers: {"X-Workspace-Token": token},
                credentials: "same-origin", cache: "no-store"
            });
            if (response.status === 403) revoke();
            return !revoked && response.ok;
        } catch {
            // No new sensitive action is allowed without a live validation.
            return false;
        }
    }
    window.IOZOContext = Object.freeze({token, valid});
    let checking = false;
    async function check() {
        if (checking || document.hidden || revoked) return;
        checking = true;
        try {
            const active = await valid();
            if (!revoked && !active) {
                window.dispatchEvent(new Event("iozo-context-clear"));
                document.body.hidden = true;
            } else if (active) {
                document.body.hidden = false;
            }
        } finally { checking = false; }
    }
    window.addEventListener("pagehide", () => {
        window.dispatchEvent(new Event("iozo-context-clear"));
        document.body.hidden = true;
    });
    window.addEventListener("pageshow", event => {
        if (event.persisted) location.reload();
        else check();
    });
    document.addEventListener("visibilitychange", check);
    window.addEventListener("focus", check);
    setInterval(check, 3000);
})();
