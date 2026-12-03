"use strict";
(() => {
    const byId = id => document.getElementById(id);
    const form = byId("metadata-form");
    const file = byId("metadata-file");
    const status = byId("metadata-status");
    const results = byId("metadata-results");
    const group = byId("metadata-group");
    const search = byId("metadata-search");
    const body = byId("metadata-body");
    const submit = byId("metadata-submit");
    const example = byId("metadata-example");
    let result = null;
    let busy = false;
    let controller = null;
    let generation = 0;

    const valueText = value => typeof value === "string" ? value : JSON.stringify(value);
    function rows() {
        return Object.entries(result.tags).map(([key, value]) => {
            const pos = key.lastIndexOf(":");
            return [pos < 0 ? "" : key.slice(0, pos), pos < 0 ? key : key.slice(pos + 1), valueText(value)];
        });
    }
    function render() {
        if (!result) return;
        const needle = search.value.toLocaleLowerCase();
        const matches = rows().filter(row => (!group.value || row[0] === group.value) &&
            row.some(value => value.toLocaleLowerCase().includes(needle)));
        body.replaceChildren();
        const fragment = document.createDocumentFragment();
        for (const row of matches) {
            const tr = document.createElement("tr");
            for (const value of row) {
                const td = document.createElement("td");
                td.textContent = value;
                tr.append(td);
            }
            fragment.append(tr);
        }
        body.append(fragment);
        byId("metadata-count").textContent = matches.length + " / " + Object.keys(result.tags).length + " balises";
    }
    function clear() {
        generation += 1;
        if (controller) controller.abort();
        result = null;
        body.replaceChildren();
        group.replaceChildren(new Option("Tous les groupes", ""));
        search.value = "";
        byId("metadata-hash").textContent = "";
        byId("metadata-summary").textContent = "";
        byId("metadata-count").textContent = "";
        results.hidden = true;
        file.value = "";
        status.textContent = "";
    }
    async function analyze(blob, name) {
        if (busy) return;
        if (!blob.size || blob.size > 32 * 1024 * 1024) {
            status.textContent = "Sélectionne un fichier non vide de 32 Mio maximum.";
            return;
        }
        clear();
        busy = true;
        const run = generation;
        controller = new AbortController();
        submit.disabled = true;
        example.disabled = true;
        status.textContent = "Analyse locale en cours…";
        try {
            const response = await fetch("/metadata", {
                method: "POST",
                headers: {"Content-Type": "application/octet-stream", "X-CSRF-Token": byId("metadata-csrf").value, "X-Workspace-Token": window.IOZOContext.token},
                body: blob,
                signal: controller.signal,
                credentials: "same-origin",
                cache: "no-store",
            });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.error || "Analyse impossible.");
            if (run !== generation) return;
            if (!await window.IOZOContext.valid() || run !== generation) {
                if (run === generation) status.textContent = "Contexte indisponible : résultat écarté.";
                return;
            }
            result = payload;
            result.filename = name;
            const groups = [...new Set(rows().map(row => row[0]))].filter(Boolean).sort();
            for (const value of groups) group.add(new Option(value, value));
            byId("metadata-summary").textContent = name + " · " + result.size + " octets";
            byId("metadata-hash").textContent = "SHA-256 : " + result.sha256;
            results.hidden = false;
            render();
            status.textContent = "Analyse terminée.";
        } catch (error) {
            if (run === generation) status.textContent = error instanceof Error ? error.message : "Analyse impossible.";
        } finally {
            controller = null;
            busy = false;
            submit.disabled = false;
            example.disabled = false;
        }
    }
    form.addEventListener("submit", event => {
        event.preventDefault();
        if (file.files.length === 1) analyze(file.files[0], file.files[0].name);
    });
    example.addEventListener("click", async () => {
        if (busy) return;
        try {
            const response = await fetch("/enquetes.png", {cache: "no-store"});
            if (!response.ok) throw new Error();
            await analyze(await response.blob(), "Exemple IOZO.png");
        } catch {
            status.textContent = "Exemple indisponible.";
        }
    });
    window.addEventListener("iozo-context-clear", clear);
    group.addEventListener("change", render);
    search.addEventListener("input", render);
    byId("metadata-clear").addEventListener("click", clear);
    byId("metadata-export").addEventListener("click", async () => {
        if (!result || !confirm("Le JSON contient toutes les balises, éventuellement des données personnelles. Exporter ce résultat ?")) return;
        if (!await window.IOZOContext.valid() || !result) return;
        const url = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2) + "\n"], {type: "application/json"}));
        const link = document.createElement("a");
        link.href = url;
        link.download = "iozo-metadata.json";
        document.body.append(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
})();
