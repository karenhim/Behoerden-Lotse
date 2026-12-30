// Behörden-Lotse: Einwilligungsdialog, Upload und Bestätigung. Keine Bibliothek.
// Nur das vom Server escapte Ergebnis-Fragment wird als HTML eingesetzt;
// alle Meldungen gehen über textContent, nie als HTML.
(function () {
  "use strict";

  var form = document.getElementById("brief-form");
  var result = document.getElementById("ergebnis");
  if (!result) { return; }

  // Der Upload ist nur auf der Startseite vorhanden; die Prüfung eines gespeicherten Briefs
  // (/pruefung/<id>) nutzt dasselbe Ergebnisfeld ohne Upload-Formular.
  function showError(message) {
    var p = document.createElement("p");
    p.className = "fehler";
    p.textContent = message;
    result.replaceChildren(p);
  }

  async function readError(response) {
    try {
      var data = await response.json();
      return data.error || "Unbekannter Fehler.";
    } catch (e) {
      return "Unbekannter Fehler (Status " + response.status + ").";
    }
  }

  if (form) { setupUpload(); }

  function setupUpload() {
    var send = form.elements["send"];
    var store = form.elements["store"];
    var learn = form.elements["learn"];
    var inputs = { foto: document.getElementById("foto"),
                   datei: document.getElementById("datei"),
                   beispiel: document.getElementById("beispiel") };
    var lang = form.elements["lang"];

    // Lernen ist nur mit Speichern möglich (D-23): gesperrt, solange Speichern aus ist.
    function syncLearn() {
      learn.disabled = !store.checked;
      if (!store.checked) { learn.checked = false; }
    }
    store.addEventListener("change", syncLearn);
    syncLearn();

    // Das zuletzt gewählte von Foto, Datei oder Beispielbrief gilt; die anderen werden geleert.
    Object.keys(inputs).forEach(function (key) {
      inputs[key].addEventListener("change", function () {
        Object.keys(inputs).forEach(function (other) {
          if (other !== key) { inputs[other].value = ""; }
        });
      });
    });

    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      var params = new URLSearchParams();
      if (send.checked) { params.set("send", "1"); }
      if (store.checked) { params.set("store", "1"); }
      if (learn.checked && !learn.disabled) { params.set("learn", "1"); }
      params.set("lang", lang.value);
      // Gezieltes Hinzufügen: Antrag und gesuchtes Datum prüft der Server erneut.
      if (form.dataset.application) { params.set("application", form.dataset.application); }
      if (form.dataset.reference) { params.set("reference", form.dataset.reference); }

      var headers = { "X-Lotse": "1" };
      var body = null;
      var file = (inputs.foto.files && inputs.foto.files[0]) ||
                 (inputs.datei.files && inputs.datei.files[0]);
      if (file) {
        headers["X-Filename"] = encodeURIComponent(file.name);
        body = file;
      } else if (inputs.beispiel.value) {
        headers["X-Sample"] = inputs.beispiel.value;
        body = "";
      } else if (send.checked) {
        return showError("Bitte ein Foto, eine Datei oder einen Beispielbrief wählen.");
      }
      // Ohne Senden antwortet der Server mit der Meldung zur Einwilligung; sie wird angezeigt.
      if (body === null) { headers["X-Filename"] = "leer.txt"; body = ""; }

      var button = form.querySelector("button[type=submit]");
      button.disabled = true;
      try {
        var response = await fetch("/api/letters?" + params.toString(),
                                   { method: "POST", headers: headers, body: body });
        var type = response.headers.get("Content-Type") || "";
        if (response.ok && type.indexOf("text/html") === 0) {
          result.innerHTML = await response.text();  // vom Server escapt (Jinja2-Autoescape)
        } else {
          showError(await readError(response));
        }
      } catch (e) {
        showError("Der Lotse ist nicht erreichbar. Läuft das Programm noch?");
      } finally {
        button.disabled = false;
      }
    });
  }

  // Bestätigung: Ereignisdelegation, das Formular entsteht erst mit dem Ergebnis. Der Browser
  // schickt nur die sichtbaren Endwerte, die Entwurfs-ID und die Versionskennung; das Original
  // kennt allein der Server. Jeder Bereich ist gesperrt, bis „Ändern“ ihn öffnet; „Änderung
  // übernehmen“ meldet nur diesen Bereich an den Server, alle anderen bleiben unberührt.
  var SELECTOR_EDITABLE = "input:not([readonly]), select:not([disabled])";

  function areaOf(root, name) {
    return root.querySelector('[data-area="' + name + '"]');
  }

  function collectSummary(form) {
    var tasks = Array.prototype.map.call(form.querySelectorAll(".aufgabe"), function (row) {
      return { ref: Number(row.dataset.ref),
               action: row.querySelector("[name=action]").value,
               deadline: row.querySelector("[name=deadline]").value || null,
               deadline_quote: row.querySelector("[name=deadline_quote]").value.trim() || null };
    });
    return { sender: form.elements["sender"].value,
             goal: form.elements["goal_text"].value, tasks: tasks };
  }

  function collectAuthority(form) {
    return { id: form.elements["authority_id"].value, name: form.elements["authority"].value };
  }

  function collectGoal(form) {
    var choice = form.elements["application_choice"].value;
    if (choice === "new") { return { mode: "new", name: form.elements["application_name"].value }; }
    if (choice === "") { return { mode: "choose" }; }
    return { mode: "existing", application_id: choice };
  }

  var COLLECT = { summary: collectSummary, authority: collectAuthority, goal: collectGoal };

  function collect(form) {
    return { summary: collectSummary(form), authority: collectAuthority(form),
             goal: collectGoal(form) };
  }

  // Ein Eintrag der Liste mit festem Namen sperrt das Namensfeld; bei den übrigen bleibt es
  // frei (Hochschule, Sonstige, Nicht in der Liste). Der Server prüft beides noch einmal.
  function syncAuthority(form, changed) {
    var select = form.elements["authority_id"];
    var option = select.options[select.selectedIndex];
    var name = form.elements["authority"];
    if (option.dataset.fixed === "1") {
      name.value = option.dataset.name;
      name.readOnly = true;
    } else {
      if (changed && name.readOnly) { name.value = form.elements["sender"].value; }
      name.readOnly = false;
    }
  }

  function setLocked(fieldset, locked) {
    fieldset.dataset.mode = locked ? "locked" : "edit";
    Array.prototype.forEach.call(fieldset.querySelectorAll("input, select"), function (el) {
      if (el.tagName === "SELECT") { el.disabled = locked; } else { el.readOnly = locked; }
    });
    fieldset.querySelector("[data-edit]").hidden = !locked;
    fieldset.querySelector("[data-apply]").hidden = locked;
    if (!locked && fieldset.dataset.area === "authority") {
      syncAuthority(fieldset.closest("form"), false);
    }
  }

  function focusFirst(root, selector) {
    var target = root.querySelector(selector);
    if (target) { target.focus(); }
  }

  result.addEventListener("change", function (event) {
    var field = event.target;
    var form = field.closest ? field.closest("form.bestaetigung") : null;
    if (!form) { return; }
    if (field.name === "authority_id") {
      syncAuthority(form, true);
    } else if (field.name === "application_choice") {
      form.querySelector(".neuer-antrag").hidden = field.value !== "new";
    }
  });

  function post(form, route, endValues) {
    var payload = { draft_id: form.dataset.draftId || null, version: Number(form.dataset.version),
                    end_values: endValues };
    return fetch("/api/letters/" + encodeURIComponent(form.dataset.letterId) + route,
                 { method: "POST",
                   headers: { "Content-Type": "application/json", "X-Lotse": "1" },
                   body: JSON.stringify(payload) });
  }

  // Fehlerantwort: 409 ersetzt die Ansicht durch den aktuellen Stand des Servers; sonst bleibt
  // das Formular mit allen Werten stehen, die Meldung erscheint, und der betroffene Bereich
  // wird geöffnet und erhält den Fokus.
  function showFailure(form, response, data) {
    var status = form.querySelector(".bestaetigung-status");
    if (response.status === 409 && data.html) {
      var holder = document.createElement("div");
      holder.innerHTML = data.html;  // vom Server escapt (Jinja2-Autoescape)
      if (data.scope === "result") {
        result.replaceChildren.apply(result, holder.childNodes);
        focusFirst(result, "h2");
      } else {
        form.replaceWith.apply(form, holder.childNodes);
        focusFirst(result, ".fehler[role=alert]");
      }
      return;
    }
    status.textContent = data.error || "Unbekannter Fehler (Status " + response.status + ").";
    var target = data.area ? areaOf(form, data.area) : null;
    if (target) {
      setLocked(target, false);
      focusFirst(target, SELECTOR_EDITABLE);
    }
  }

  // Der Behördenwechsel lädt nur den Antragsbereich neu; eine noch nicht übernommene Eingabe
  // dort (neuer Name, gewählter Antrag der neuen Behörde) bleibt erhalten.
  function captureGoal(form) {
    return { choice: form.elements["application_choice"].value,
             name: form.elements["application_name"].value,
             open: areaOf(form, "goal").dataset.mode === "edit" };
  }

  function replaceGoal(form, html, saved) {
    var holder = document.createElement("div");
    holder.innerHTML = html;  // vom Server escapt (Jinja2-Autoescape)
    var fresh = holder.firstElementChild;
    areaOf(form, "goal").replaceWith(fresh);
    var select = fresh.querySelector("select[name=application_choice]");
    var offered = Array.prototype.some.call(select.options, function (o) {
      return o.value === saved.choice;
    });
    if (saved.choice !== "" && offered) { select.value = saved.choice; }
    if (saved.choice === "new") {
      fresh.querySelector("input[name=application_name]").value = saved.name;
    }
    fresh.querySelector(".neuer-antrag").hidden = select.value !== "new";
    setLocked(fresh, !saved.open);
  }

  async function applyArea(form, fieldset, button) {
    var area = fieldset.dataset.area;
    var status = form.querySelector(".bestaetigung-status");
    var saved = area === "authority" ? captureGoal(form) : null;
    var endValues = {};
    endValues[area] = COLLECT[area](form);
    button.disabled = true;
    try {
      var response = await post(form, "/review", endValues);
      var data = await response.json().catch(function () { return {}; });
      if (response.ok) {
        form.dataset.version = String(data.version);
        status.textContent = "Änderung übernommen.";
        setLocked(fieldset, true);
        if (saved && data.goal_html) { replaceGoal(form, data.goal_html, saved); }
        return;
      }
      showFailure(form, response, data);
    } catch (e) {
      status.textContent = "Die Änderung konnte nicht gesendet werden. Bitte noch einmal versuchen.";
    } finally {
      button.disabled = false;
    }
  }

  result.addEventListener("click", function (event) {
    var button = event.target.closest ? event.target.closest("button[data-edit], button[data-apply]")
                                      : null;
    if (!button) { return; }
    var fieldset = button.closest("fieldset[data-area]");
    var form = button.closest("form.bestaetigung");
    if (button.hasAttribute("data-edit")) {
      setLocked(fieldset, false);
      focusFirst(fieldset, SELECTOR_EDITABLE);
      return;
    }
    applyArea(form, fieldset, button);
  });

  result.addEventListener("submit", async function (event) {
    var confirmation = event.target.closest("form.bestaetigung");
    if (!confirmation) { return; }
    event.preventDefault();
    var button = confirmation.querySelector("button[type=submit]");
    if (button.disabled) { return; }
    button.disabled = true;  // Doppelklick: während der Anfrage gesperrt
    var status = confirmation.querySelector(".bestaetigung-status");
    try {
      var response = await post(confirmation, "/confirm", collect(confirmation));
      var type = response.headers.get("Content-Type") || "";
      if (response.ok && type.indexOf("text/html") === 0) {
        result.innerHTML = await response.text();  // vom Server escapt (Jinja2-Autoescape)
        focusFirst(result, "h2");
        return;
      }
      var data = await response.json().catch(function () { return {}; });
      showFailure(confirmation, response, data);
      button.disabled = false;
    } catch (e) {
      status.textContent = "Die Bestätigung konnte nicht gesendet werden. Bitte noch einmal versuchen.";
      button.disabled = false;
    }
  });
})();
