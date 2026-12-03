"use strict";

const $ = id => document.getElementById(id);

let csrfToken = "";
let currentUser = null;


function notify(message, success = true) {

    const element = $("notification");

    element.textContent = message;
    element.className = success ? "good" : "bad";
    element.hidden = false;
}


async function api(path, options = {}) {

    const headers = new Headers(options.headers || {});

    if (options.method === "POST") {
        headers.set("X-CSRF-Token", csrfToken);
    }

    const response = await fetch(path, {
        ...options,
        headers,
        credentials: "same-origin"
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            data.error || "The request failed."
        );
    }

    return data;
}


function postJSON(path, data) {

    return api(path, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    });
}


function bindForm(id, handler) {

    $(id).addEventListener("submit", async event => {

        event.preventDefault();

        const form = event.currentTarget;

        const button = form.querySelector(
            'button[type="submit"]'
        );

        button.disabled = true;

        try {

            await handler(form);

        } catch (error) {

            notify(error.message, false);

        } finally {

            form.querySelectorAll(
                'input[type="password"]'
            ).forEach(input => input.value = "");

            button.disabled = false;
        }
    });
}


function showPage(name) {

    $("notification").hidden = true;

    document.querySelectorAll(".page").forEach(page => {
        page.hidden = page.id !== name;
    });

    document.querySelectorAll("[data-page]").forEach(button => {
        button.classList.toggle(
            "active",
            button.dataset.page === name
        );
    });

    if (name === "dashboard") {
        loadDashboard().catch(
            error => notify(error.message, false)
        );
    }

    if (name === "transfer") {
        loadInvestigators().catch(
            error => notify(error.message, false)
        );
    }

    if (name === "blockchain") {
        loadBlockchain().catch(
            error => notify(error.message, false)
        );
    }
    if (name === "network") {
        loadNetwork().catch(
            error => notify(error.message, false)
        );
    }
}


function showWorkspace(username) {

    currentUser = username;

    $("username-display").textContent = username;

    $("login-screen").hidden = true;
    $("workspace").hidden = false;
    $("account").hidden = false;

    showPage("dashboard");
}


function showLogin() {

    currentUser = null;

    $("workspace").hidden = true;
    $("account").hidden = true;
    $("login-screen").hidden = false;

    document.querySelectorAll(
        "#workspace form"
    ).forEach(form => form.reset());

    $("evidence-table").replaceChildren();
    $("history-results").replaceChildren();
    $("blockchain-results").replaceChildren();

    $("verification-result").hidden = true;
}


async function initialize() {

    const state = await api("/api/session");

    csrfToken = state.csrf_token;

    if (state.authenticated) {
        showWorkspace(state.username);
    } else {
        showLogin();
    }
}


async function loadDashboard() {

    const data = await api("/api/dashboard");

    if (!currentUser) return;

    $("evidence-count").textContent =
        data.total_evidence;

    $("block-count").textContent =
        data.total_blocks;

    $("investigator-count").textContent =
        data.total_investigators;

    $("chain-status").textContent =
        data.chain_valid ? "Valid" : "Invalid";

    $("chain-status").className =
        data.chain_valid ? "good" : "bad";

    const table = $("evidence-table");

    table.replaceChildren();

    if (data.evidence.length === 0) {

        const row = table.insertRow();
        const cell = row.insertCell();

        cell.colSpan = 4;
        cell.textContent = "No evidence registered yet.";

        return;
    }

    data.evidence.forEach(item => {

        const row = table.insertRow();

        [
            item.evidence_id,
            item.filename,
            item.custodian,
            item.file_hash
        ].forEach(value => {
            row.insertCell().textContent = value;
        });
    });
}


async function loadInvestigators() {

    const data = await api("/api/investigators");

    const select = $("recipient");

    select.replaceChildren();

    data.investigators
        .filter(username => username !== currentUser)
        .forEach(username => {

            const option = document.createElement("option");

            option.value = username;
            option.textContent = username;

            select.appendChild(option);
        });
}


function createDetailCard(title, fields) {

    const card = document.createElement("article");

    card.className = "panel";

    const heading = document.createElement("h3");

    heading.textContent = title;
    card.appendChild(heading);

    fields.forEach(([label, value]) => {

        const caption = document.createElement("label");

        caption.textContent = label;

        const content = document.createElement("pre");

        content.textContent = String(value ?? "N/A");

        card.append(caption, content);
    });

    return card;
}


async function loadBlockchain() {

    const data = await api("/api/blockchain");

    const container = $("blockchain-results");

    container.replaceChildren();

    const summary = document.createElement("p");

    summary.textContent =
        `${data.length} blocks | ` +
        (data.valid ? "Valid blockchain" : "Invalid blockchain");

    summary.className = data.valid ? "good" : "bad";

    container.appendChild(summary);

    data.chain.forEach(block => {

        const card = createDetailCard(
            block.index === 0
                ? "Block 0 - Genesis"
                : `Block ${block.index}`,
            [
                ["Timestamp (UTC)", block.timestamp],
                ["Block hash", block.hash],
                ["Previous hash", block.previous_hash],
                ["Proof of Work nonce", block.nonce],
                [
                    "Signed records",
                    JSON.stringify(block.records, null, 2)
                ]
            ]
        );

        container.appendChild(card);
    });
}


bindForm("login-form", async form => {

    const data = Object.fromEntries(new FormData(form));

    const result = await postJSON("/api/login", data);

    csrfToken = result.csrf_token;

    form.reset();

    showWorkspace(result.username);

    notify("Investigator authenticated successfully.");
});


bindForm("register-form", async form => {

    const result = await api("/api/evidence/register", {
        method: "POST",
        body: new FormData(form)
    });

    form.reset();

    notify(
        result.message +
        ` Block ${result.block.index} created.`
    );
});


bindForm("transfer-form", async form => {

    const result = await postJSON(
        "/api/evidence/transfer",
        Object.fromEntries(new FormData(form))
    );

    form.reset();

    notify(result.message);
});


bindForm("verify-form", async form => {

    $("verification-result").hidden = true;

    const result = await api("/api/evidence/verify", {
        method: "POST",
        body: new FormData(form)
    });

    $("verification-result").hidden = false;

    $("verification-status").textContent =
        result.verified
            ? "Integrity verified"
            : "Integrity check failed - file differs";

    $("verification-status").className =
        result.verified ? "good" : "bad";

    $("original-hash").textContent =
        result.original_hash;

    $("submitted-hash").textContent =
        result.submitted_hash;

    notify(result.message, result.verified);
});


bindForm("history-form", async form => {

    const data = new FormData(form);

    const id = encodeURIComponent(
        data.get("evidence_id").trim()
    );

    const container = $("history-results");

    container.replaceChildren();

    const result = await api(
        `/api/evidence/${id}/history`
    );

    result.history.forEach(event => {

        const card = createDetailCard(
            `${event.action} - Block ${event.block_index}`,
            [
                ["Timestamp (UTC)", event.timestamp],
                ["Investigator", event.actor],
                ["Recipient", event.recipient],
                ["Block hash", event.block_hash],
                ["Digital signature", event.signature]
            ]
        );

        container.appendChild(card);
    });

    notify("Evidence custody history loaded.");
});


$("logout-button").addEventListener("click", async () => {

    try {

        await postJSON("/api/logout", {});

        showLogin();

        await initialize();

        notify("Logged out successfully.");

    } catch (error) {

        notify(error.message, false);
    }
});


$("refresh-button").addEventListener("click", () => {

    loadDashboard().catch(
        error => notify(error.message, false)
    );
});


$("load-chain-button").addEventListener("click", () => {

    loadBlockchain().catch(
        error => notify(error.message, false)
    );
});


document.querySelectorAll("[data-page]").forEach(button => {

    button.addEventListener("click", () => {

        showPage(button.dataset.page);
    });
});

async function loadNetwork() {

    const data = await api("/api/network");

    $("network-status").textContent =
        JSON.stringify(data, null, 2);
}


bindForm("peer-form", async form => {

    const data = Object.fromEntries(
        new FormData(form)
    );

    const result = await postJSON(
        "/api/network/register",
        data
    );

    await loadNetwork();

    form.reset();

    notify(result.message);
});


$("sync-button").addEventListener("click", async () => {

    const button = $("sync-button");

    button.disabled = true;

    try {

        const result = await postJSON(
            "/api/network/synchronize",
            {}
        );

        $("sync-results").textContent =
            JSON.stringify(result, null, 2);

        await loadNetwork();

        notify(
            "Synchronization request completed. Review the results.",
            true
        );

    } catch (error) {

        notify(error.message, false);

    } finally {

        button.disabled = false;
    }
});
initialize().catch(
    error => notify(error.message, false)
);
