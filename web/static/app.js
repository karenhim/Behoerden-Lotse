// Behörden-Lotse: Einwilligungsdialog, Upload und Bestätigung. Keine Bibliothek.
// Nur das vom Server escapte Ergebnis-Fragment wird als HTML eingesetzt;
// alle Meldungen gehen über textContent, nie als HTML.
(function () {
  "use strict";

  var form = document.getElementById("brief-form");
  var result = document.getElementById("ergebnis");
  if (!form || !result) { return; }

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

  form.addEventListener("submit", async function (event) {
    event.preventDefault();
    var params = new URLSearchParams();
    if (send.checked) { params.set("send", "1"); }
    if (store.checked) { params.set("store", "1"); }
    if (learn.checked && !learn.disabled) { params.set("learn", "1"); }
    params.set("lang", lang.value);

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

  // Bestätigung: Ereignisdelegation, das Formular entsteht erst mit dem Ergebnis. Der Browser
  // schickt nur die sichtbaren Endwerte, die Entwurfs-ID und die Versionskennung; das Original
  // kennt allein der Server.
  function collect(form) {
    var tasks = Array.prototype.map.call(form.querySelectorAll(".aufgabe"), function (row) {
      return { ref: Number(row.dataset.ref),
               action: row.querySelector("[name=action]").value,
               deadline: row.querySelector("[name=deadline]").value || null };
    });
    var choice = form.elements["application_choice"].value;
    return {
      summary: { sender: form.elements["sender"].value,
                 goal: form.elements["goal_text"].value, tasks: tasks },
      authority: { id: form.elements["authority_id"].value,
                   name: form.elements["authority"].value },
      goal: choice === "new" ? { mode: "new", name: form.elements["application_name"].value }
          : choice === "" ? { mode: "choose" }
          : { mode: "existing", application_id: choice }
    };
  }

  // Ein Eintrag der Liste mit festem Namen sperrt das Namensfeld; bei den übrigen bleibt es
  // frei (Hochschule, Sonstige, Nicht in der Liste). Der Server prüft beides noch einmal.
  result.addEventListener("change", function (event) {
    var field = event.target;
    var area = field.closest ? field.closest("form.bestaetigung") : null;
    if (!area) { return; }
    if (field.name === "authority_id") {
      var option = field.options[field.selectedIndex];
      var name = area.elements["authority"];
      if (option.dataset.fixed === "1") {
        name.value = option.dataset.name;
        name.readOnly = true;
      } else {
        if (name.readOnly) { name.value = area.elements["sender"].value; }
        name.readOnly = false;
      }
    } else if (field.name === "application_choice") {
      area.querySelector(".neuer-antrag").hidden = field.value !== "new";
    }
  });

  function focusFirst(root, selector) {
    var target = root.querySelector(selector);
    if (target) { target.focus(); }
  }

  result.addEventListener("submit", async function (event) {
    var confirmation = event.target.closest("form.bestaetigung");
    if (!confirmation) { return; }
    event.preventDefault();
    var button = confirmation.querySelector("button[type=submit]");
    if (button.disabled) { return; }
    button.disabled = true;  // Doppelklick: während der Anfrage gesperrt
    var status = confirmation.querySelector(".bestaetigung-status");
    var payload = { draft_id: confirmation.dataset.draftId,
                    version: Number(confirmation.dataset.version),
                    end_values: collect(confirmation) };
    try {
      var response = await fetch("/api/letters/" + encodeURIComponent(confirmation.dataset.letterId) +
                                 "/confirm",
                                 { method: "POST",
                                   headers: { "Content-Type": "application/json", "X-Lotse": "1" },
                                   body: JSON.stringify(payload) });
      var type = response.headers.get("Content-Type") || "";
      if (response.ok && type.indexOf("text/html") === 0) {
        result.innerHTML = await response.text();  // vom Server escapt (Jinja2-Autoescape)
        focusFirst(result, "h2");
        return;
      }
      var data = await response.json().catch(function () { return {}; });
      if (response.status === 409 && data.html) {  // aktueller Stand statt Teiländerung
        var holder = document.createElement("div");
        holder.innerHTML = data.html;  // vom Server escapt (Jinja2-Autoescape)
        if (data.scope === "result") {
          result.replaceChildren.apply(result, holder.childNodes);
          focusFirst(result, "h2");
        } else {
          confirmation.replaceWith.apply(confirmation, holder.childNodes);
          focusFirst(result, ".fehler[role=alert]");
        }
        return;
      }
      status.textContent = data.error || "Unbekannter Fehler (Status " + response.status + ").";
      button.disabled = false;
    } catch (e) {
      status.textContent = "Die Bestätigung konnte nicht gesendet werden. Bitte noch einmal versuchen.";
      button.disabled = false;
    }
  });
})();
