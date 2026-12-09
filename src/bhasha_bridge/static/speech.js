"use strict";
(() => {
  const el = id => document.getElementById(id);
  const start = el("record-start"), stop = el("record-stop"), file = el("speech-wav");
  const discard = el("speech-discard"), transcribe = el("speech-transcribe");
  const confirm = el("speech-confirm"), review = el("speech-review");
  const play = el("speech-play"), outputAudio = el("speech-output-audio");
  const transcript = el("speech-transcript"), translation = el("speech-translation");
  const speechDirection = el("speech-direction");
  const mode = el("speech-mode"), permission = el("audio-permission"), kind = el("audio-kind");
  const status = el("speech-status"), recordingState = el("recording-state"), preview = el("speech-preview");
  const save = el("save-recording");
  const LANG_NAMES = {kn: "Kannada", hi: "Hindi"};
  let audio = null, url = null, outputUrl = null, turn = null, busy = false, generation = 0, pendingInvalidation = null, activeScope = null, queuedScope = null;
  let stream = null, context = null, source = null, processor = null, gain = null;
  let chunks = [], frames = 0, recording = false, requestingPermission = false, controller = null;

  function activePair() {
    const raw = (speechDirection && speechDirection.value) || "kn-hi";
    return raw === "hi-kn" ? ["hi", "kn"] : ["kn", "hi"];
  }
  function updateDirectionLabels() {
    const [src, tgt] = activePair();
    const srcName = LANG_NAMES[src], tgtName = LANG_NAMES[tgt];
    start.textContent = `Record ${srcName} speech`;
    transcribe.textContent = `Transcribe ${srcName} audio`;
    confirm.textContent = `Confirm ${srcName} transcript and translate to ${tgtName}`;
    review.textContent = `Mark this ${tgtName} text as reviewed by me`;
    const tLabel = el("speech-transcript-label"); if (tLabel) tLabel.textContent = `${srcName} transcript — correct recognition errors`;
    const oLabel = el("speech-translation-label"); if (oLabel) oLabel.textContent = `${tgtName} text — review and correct before communication`;
    transcript.lang = src; el("asr-original").lang = src;
    translation.lang = tgt; el("speech-model-translation").lang = tgt;
  }

  function controls() {
    start.disabled = busy || recording || requestingPermission || !permission.checked || kind.value !== "fictional-consented";
    stop.disabled = !recording;
    file.disabled = busy || recording || requestingPermission;
    transcribe.disabled = busy || recording || !audio || !permission.checked;
    discard.disabled = !audio && !turn && !recording && !busy && !requestingPermission;
    transcript.disabled = busy || !turn;
    mode.disabled = busy || !turn;
    if (speechDirection) speechDirection.disabled = busy || recording || requestingPermission;
    translation.disabled = busy || !turn?.translation;
    confirm.disabled = busy || !!pendingInvalidation || !!queuedScope || !turn || !transcript.value.trim();
    review.disabled = busy || !!pendingInvalidation || !!queuedScope || turn?.state !== "awaiting_translation_review" || !translation.value.trim();
    if (play) play.disabled = busy || !!pendingInvalidation || !!queuedScope || play.dataset?.ttsConfigured !== "true" || turn?.state !== "reviewed_for_communication";
    kind.disabled = busy || recording || requestingPermission;
    permission.disabled = busy || recording || requestingPermission;
  }
  function clearOutputAudio() {
    if (outputAudio) { outputAudio.pause?.(); outputAudio.removeAttribute?.("src"); outputAudio.load?.(); outputAudio.hidden = true; }
    if (outputUrl) URL.revokeObjectURL(outputUrl);
    outputUrl = null;
  }
  function clearTranslation() {
    clearOutputAudio();
    translation.value = ""; el("speech-model-translation").textContent = "";
    el("speech-warnings").replaceChildren(); el("speech-matches").textContent = "";
  }
  async function api(path, body, method = "POST") {
    const response = await fetch(path, {method, headers: body ? {"Content-Type":"application/json"} : {},
      body: body ? JSON.stringify(body) : undefined});
    const data = await response.json();
    if (!response.ok) throw new Error(data.error?.message || "The local service could not process this turn.");
    return data;
  }
  async function eraseTurn() {
    const old = turn; turn = null; queuedScope = null;
    if (old) { try { await api(`/api/speech/${old.turn_id}`, null, "DELETE"); } catch (_) { /* TTL also bounds text retention. */ } }
  }
  function releaseAudio(clearFile = true) {
    preview.pause(); preview.removeAttribute("src"); preview.load(); preview.hidden = true;
    if (url) URL.revokeObjectURL(url);
    url = null; audio = null; save.hidden = true; save.removeAttribute("href"); if (clearFile) file.value = "";
  }
  async function releaseMicrophone() {
    recording = false;
    if (processor) { processor.port.onmessage = null; processor.disconnect(); processor = null; }
    if (source) { source.disconnect(); source = null; }
    if (gain) { gain.disconnect(); gain = null; }
    if (stream) { stream.getTracks().forEach(track => track.stop()); stream = null; }
    const old = context; context = null;
    if (old && old.state !== "closed") await old.close();
  }
  function chooseAudio(blob) {
    const [src] = activePair();
    releaseAudio(false); audio = blob; url = URL.createObjectURL(blob);
    preview.src = url; preview.hidden = false; save.href = url; save.hidden = false;
    save.download = blob.name || `fictional-${LANG_NAMES[src].toLowerCase()}.wav`;
    recordingState.textContent = `Audio ready (${(blob.size / 1024).toFixed(0)} KiB). Preview it, then choose Transcribe.`;
    controls();
  }
  function encodeWav(parts, count, rate) {
    const buffer = new ArrayBuffer(44 + count * 2), view = new DataView(buffer);
    const label = (offset, text) => [...text].forEach((char, i) => view.setUint8(offset + i, char.charCodeAt(0)));
    label(0,"RIFF"); view.setUint32(4,36+count*2,true); label(8,"WAVE"); label(12,"fmt ");
    view.setUint32(16,16,true); view.setUint16(20,1,true); view.setUint16(22,1,true);
    view.setUint32(24,rate,true); view.setUint32(28,rate*2,true); view.setUint16(32,2,true); view.setUint16(34,16,true);
    label(36,"data"); view.setUint32(40,count*2,true);
    let offset = 44;
    for (const part of parts) for (const sample of part) {
      view.setInt16(offset, Math.max(-32768, Math.min(32767, Math.round(sample * 32768))), true); offset += 2;
    }
    return new Blob([buffer], {type:"audio/wav"});
  }
  async function stopRecording() {
    if (!recording) return;
    const rate = context.sampleRate, parts = chunks, count = frames;
    chunks = []; frames = 0;
    await releaseMicrophone();
    if (count) chooseAudio(encodeWav(parts,count,rate));
    else recordingState.textContent = "No microphone samples received. Try again or upload a WAV.";
    controls();
  }
  start.addEventListener("click", async () => {
    if (!permission.checked || kind.value !== "fictional-consented") {
      status.textContent = "Microphone recording requires the speaker's consent and a fictional scenario."; return;
    }
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioContext || !window.AudioWorkletNode) {
      status.textContent = "This browser does not support the PCM microphone recorder. Use a current browser at localhost, or upload a PCM WAV."; return;
    }
    const mine = ++generation; requestingPermission = true; controls();
    let acquired = null, created = null;
    status.textContent = "Requesting microphone permission…";
    try {
      await eraseTurn(); clearTranslation(); transcript.value = ""; el("asr-original").textContent = ""; releaseAudio();
      if (mine !== generation) return;
      acquired = await navigator.mediaDevices.getUserMedia({audio:{channelCount:1},video:false});
      if (mine !== generation) { acquired.getTracks().forEach(track => track.stop()); return; }
      stream = acquired; created = new AudioContext(); context = created;
      await created.audioWorklet.addModule("/static/pcm-capture.js");
      await created.resume();
      if (mine !== generation) { acquired.getTracks().forEach(track => track.stop()); if (created.state !== "closed") await created.close(); return; }
      stream = acquired; context = created;
      source = context.createMediaStreamSource(stream); processor = new AudioWorkletNode(context,"bhasha-pcm-capture");
      gain = context.createGain(); gain.gain.value = 0;
      chunks = []; frames = 0; recording = true;
      processor.port.onmessage = event => {
        if (!recording) return;
        const [src] = activePair();
        const remaining = Math.floor(context.sampleRate * 30) - frames;
        const part = event.data.slice(0,remaining); chunks.push(part); frames += part.length;
        recordingState.textContent = `Recording ${LANG_NAMES[src]}: ${(frames/context.sampleRate).toFixed(1)} / 30 seconds. Stop when the turn is complete.`;
        if (frames >= context.sampleRate * 30) void stopRecording();
      };
      source.connect(processor); processor.connect(gain); gain.connect(context.destination);
      status.textContent = "Recording. Nothing is sent until you stop and choose Transcribe.";
    } catch (error) {
      acquired?.getTracks().forEach(track => track.stop());
      if (created && created.state !== "closed") await created.close();
      if (mine === generation) {
        stream = null; context = null;
        status.textContent = error.name === "NotAllowedError" ? "Microphone permission was denied. Allow it in browser settings, or upload a WAV." : "Microphone capture failed. Check the device/browser, or upload a PCM WAV.";
      }
    } finally { if (mine === generation) requestingPermission = false; controls(); }
  });
  stop.addEventListener("click", () => { void stopRecording(); });
  file.addEventListener("change", async () => {
    const selected = file.files[0]; if (!selected) return;
    ++generation; await eraseTurn(); clearTranslation(); transcript.value = ""; el("asr-original").textContent = "";
    if (!selected.name.toLowerCase().endsWith(".wav") || selected.size > 20*1024*1024 || !selected.size) {
      releaseAudio(); status.textContent = "Choose a nonempty PCM WAV no larger than 20 MiB."; controls(); return;
    }
    chooseAudio(selected); status.textContent = "Preview the file and confirm recording permission before transcription.";
  });
  discard.addEventListener("click", async () => {
    ++generation; controller?.abort(); requestingPermission = false;
    await releaseMicrophone(); await eraseTurn(); releaseAudio(); chunks = []; frames = 0;
    transcript.value = ""; el("asr-original").textContent = ""; clearTranslation();
    recordingState.textContent = "Turn and audio discarded."; status.textContent = "Ready for another turn."; controls();
  });
  transcribe.addEventListener("click", async () => {
    if (!audio || !permission.checked) return;
    const [src] = activePair();
    const srcName = LANG_NAMES[src];
    const mine = ++generation; busy = true; controls(); controller = new AbortController();
    try {
      await eraseTurn(); clearTranslation(); transcript.value = "";
      status.textContent = `Transcribing ${srcName}. The first request also loads ASR…`;
      const response = await fetch("/api/speech/transcribe", {method:"POST",body:audio,signal:controller.signal,
        headers:{"Content-Type":"audio/wav","X-Audio-Permission":"confirmed","X-Audio-Kind":kind.value,"X-Audio-Language":src}});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error?.message || "Transcription failed.");
      if (mine !== generation) { void api(`/api/speech/${data.turn_id}`,null,"DELETE").catch(() => {}); return; }
      turn = data; transcript.value = data.transcript; el("asr-original").textContent = data.asr_transcript;
      status.textContent = `ASR completed in ${data.timing.inference_seconds.toFixed(2)} s. Review/correct ${srcName}, then explicitly confirm it. Nothing has been translated.`;
    } catch (error) { if (mine === generation) status.textContent = error.name === "AbortError" ? "Transcription cancelled in the browser." : error.message; }
    finally {
      if (mine === generation) {
        releaseAudio();
        recordingState.textContent = "Audio released after processing. Record or upload again for another transcription.";
      }
      busy = false; controller = null; controls();
    }
  });
  function invalidate(scope) {
    if (!turn) return;
    clearOutputAudio();
    if (scope === "transcript") clearTranslation();
    if (pendingInvalidation) {
      if (scope === "transcript" && activeScope !== "transcript") queuedScope = "transcript";
      else if (!queuedScope && scope !== activeScope) queuedScope = scope;
      controls();
      return;
    }
    const mine = generation;
    activeScope = scope;
    pendingInvalidation = api(`/api/speech/${turn.turn_id}/invalidate`,{revision:turn.revision,scope})
      .then(data => { if (mine === generation) turn = data; })
      .catch(error => { if (mine === generation) { turn = null; queuedScope = null; status.textContent = error.message + " Transcribe again."; } })
      .finally(() => {
        pendingInvalidation = null; activeScope = null;
        const next = mine === generation && turn ? queuedScope : null;
        queuedScope = null;
        if (next) invalidate(next);
        else controls();
      });
    status.textContent = "Input edited. Previous confirmation is invalidated; review again."; controls();
  }
  transcript.addEventListener("input", () => { invalidate("transcript"); controls(); });
  mode.addEventListener("change", () => { invalidate("transcript"); });
  translation.addEventListener("input", () => { invalidate("translation"); controls(); });
  confirm.addEventListener("click", async () => {
    if (!turn || !transcript.value.trim() || pendingInvalidation) return;
    const [, tgt] = activePair();
    const tgtName = LANG_NAMES[tgt];
    const mine = generation; busy = true; controls();
    status.textContent = `Translating the confirmed transcript to ${tgtName}. First use loads IndicTrans2…`;
    try {
      const data = await api(`/api/speech/${turn.turn_id}/translate`,{text:transcript.value,mode:mode.value,confirmed:true,revision:turn.revision});
      if (mine !== generation) return;
      turn = data; translation.value = data.translation.translation;
      el("speech-model-translation").textContent = data.translation.translation;
      el("speech-warnings").replaceChildren();
      for (const warning of data.translation.warnings) { const item = document.createElement("li"); item.textContent = warning.code + ": " + warning.message; el("speech-warnings").appendChild(item); }
      el("speech-matches").textContent = "Matched provisional terms: " + (data.translation.matched_terms.map(term => `${term.text} [${term.concept}; ${term.review_status}]`).join(", ") || "none");
      status.textContent = `${tgtName} generated in ${data.translation.timing.inference_seconds.toFixed(2)} s (${data.translation.mode}). Review/correct it before communication. Clinical validation is pending.`;
    } catch (error) { if (mine === generation) { clearTranslation(); turn = {...turn,translation:null,state:"awaiting_transcript_confirmation",review_status:"unreviewed"}; status.textContent = error.message; } }
    finally { busy = false; controls(); }
  });
  review.addEventListener("click", async () => {
    if (!turn || pendingInvalidation) return;
    const [, tgt] = activePair();
    const tgtName = LANG_NAMES[tgt];
    const mine = generation; busy = true; controls();
    try {
      const data = await api(`/api/speech/${turn.turn_id}/review`,{text:translation.value,confirmed:true,revision:turn.revision});
      if (mine !== generation) return;
      turn = data;
      const ttsReady = play && play.dataset?.ttsConfigured === "true";
      status.textContent = `${tgtName} text marked as reviewed by you. This is not clinical validation. Any edit requires another review; ` + (ttsReady ? "you may now play spoken output." : "no speech playback is configured.");
    } catch (error) { if (mine === generation) status.textContent = error.message; }
    finally { busy = false; controls(); }
  });
  if (play) play.addEventListener("click", async () => {
    if (!turn || pendingInvalidation || queuedScope || turn.state !== "reviewed_for_communication" || play.dataset?.ttsConfigured !== "true") return;
    const mine = generation; busy = true; controls();
    status.textContent = "Synthesizing reviewed translation…";
    try {
      const response = await fetch(`/api/speech/${turn.turn_id}/synthesize`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({revision: turn.revision}),
      });
      if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.error?.message || "Speech synthesis failed.");
      }
      const blob = await response.blob();
      if (mine !== generation) return;
      clearOutputAudio();
      outputUrl = URL.createObjectURL(blob);
      if (outputAudio) { outputAudio.src = outputUrl; outputAudio.hidden = false; void outputAudio.play?.(); }
      status.textContent = "Reviewed translation audio ready for playback. Any edit invalidates this output.";
    } catch (error) { if (mine === generation) status.textContent = error.message; }
    finally { busy = false; controls(); }
  });
  if (speechDirection) speechDirection.addEventListener("change", async () => {
    ++generation; await eraseTurn(); clearTranslation(); transcript.value = ""; el("asr-original").textContent = "";
    updateDirectionLabels(); status.textContent = "Speech direction changed. Record or upload audio for this direction."; controls();
  });
  permission.addEventListener("change", controls); kind.addEventListener("change", controls);
  window.addEventListener("pagehide", () => { ++generation; controller?.abort(); void releaseMicrophone(); releaseAudio(); clearOutputAudio(); });
  updateDirectionLabels();
  controls();
})();
