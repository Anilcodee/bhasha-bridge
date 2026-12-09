"use strict";

const button = document.getElementById("translate-button");
const sourceText = document.getElementById("recognized");
const output = document.getElementById("translated");
const status = document.getElementById("translation-status");
const direction = document.getElementById("direction");

const mode = document.getElementById("mode");
const warnings = document.getElementById("clinical-warnings");
const matches = document.getElementById("matched-terms");
const reviewed = document.getElementById("human-reviewed");

function clearOutput() {
  output.value = "";
  status.textContent = "";
  warnings.replaceChildren();
  matches.textContent = "";
  reviewed.checked = false;
  reviewed.disabled = true;
}
sourceText.addEventListener("input", clearOutput);
direction.addEventListener("change", clearOutput);
mode.addEventListener("change", clearOutput);

button.addEventListener("click", async () => {
  clearOutput();
  if (!sourceText.value.trim()) {
    status.textContent = "Enter some text first.";
    return;
  }
  const [source, target] = direction.value.split("-");
  const submittedText = sourceText.value;
  const submittedDirection = direction.value;
  const submittedMode = mode.value;
  button.disabled = true;
  status.textContent = "Translating. The first request also loads the model…";
  try {
    const response = await fetch("/api/translate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ source, target, text: submittedText, mode: submittedMode }),
    });
    const data = await response.json();
    // Never show stale output after the user changes text/direction during a request.
    if (sourceText.value !== submittedText || direction.value !== submittedDirection || mode.value !== submittedMode) {
      status.textContent = "Input changed. Translate the updated text.";
      return;
    }
    if (!response.ok) throw new Error(data.error?.message || "Translation failed.");
    output.value = data.translation;
    reviewed.checked = false;
    reviewed.disabled = false;
    for (const warning of data.warnings) {
      const item = document.createElement("li");
      item.textContent = warning.code + ": " + warning.message;
      warnings.appendChild(item);
    }
    matches.textContent = data.matched_terms.map(term => term.text + " [" + term.concept + "; " + term.review_status + "]").join(", ") || "None matched";
    status.textContent = `${data.mode} mode: translated in ${data.timing.inference_seconds.toFixed(2)} s` +
      (data.timing.load_seconds > 0 ? `; model loaded in ${data.timing.load_seconds.toFixed(2)} s.` : ".") +
      " Human review required. " + data.safety_notice;
  } catch (error) {
    output.value = "";
    status.textContent = error.message || "The translation service could not be reached.";
  } finally {
    button.disabled = false;
  }
});
