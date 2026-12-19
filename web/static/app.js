// Behörden-Lotse: Einwilligungsdialog, Upload und Korrektur. Keine Bibliothek.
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

  // Korrektur: Ereignisdelegation, das Formular entsteht erst mit dem Ergebnis.
  result.addEventListener("submit", async function (event) {
    var correction = event.target.closest("form.korrektur");
    if (!correction) { return; }
    event.preventDefault();
    var status = correction.querySelector(".korrektur-status");
    var payload = { field: correction.elements["field"].value,
                    value: correction.elements["value"].value };
    try {
      var response = await fetch("/api/letters/" + encodeURIComponent(correction.dataset.id) +
                                 "/korrektur",
                                 { method: "POST",
                                   headers: { "Content-Type": "application/json", "X-Lotse": "1" },
                                   body: JSON.stringify(payload) });
      var data = await response.json();
      status.textContent = data.message || data.error || "Unbekannter Fehler.";
    } catch (e) {
      status.textContent = "Die Korrektur konnte nicht gesendet werden.";
    }
  });
})();
