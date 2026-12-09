# Current WSL setup and execution

Verified 2026-11-22 for R01-R03 and Q01. **Stage 1 is complete:** the approved pinned checkpoint has been downloaded, checksum-verified and executed in both directions, including CLI, Flask and Windows browser tests. The user explicitly approved the approximately 1.3 GB acquisition and confirmed gated access. Do not ask for this approval again for the same authorized snapshot. Do not redownload the installed snapshot to run a test.

See [the results report](BASELINE_RESULTS.md) for all actual outputs, performance, source manifest and limitations. ASR, TTS, microphone recording, speech confirmation and healthcare glossary implementation are not part of this completed stage.

## Existing installation

| Item | Verified value |
| --- | --- |
| Distro | `Ubuntu`, WSL2, Ubuntu 26.04.1 LTS |
| Repository on Windows | `C:/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge` |
| Same checkout in Linux | `/mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge` |
| Linux user | `aaditya24004` |
| Managed Python | CPython 3.12.16, installed with uv 0.13.9 |
| Model venv | `/home/aaditya24004/.venvs/bhasha-model` |
| Model snapshot | `/home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582` |
| HF cache/credentials | `/home/aaditya24004/.cache/huggingface`, outside Git |
| CPU / WSL RAM | AMD Ryzen 7 5700U, 16 logical CPUs; about 7.4 GiB RAM, 2 GiB swap |
| Runtime | torch 2.6.0+cpu, transformers 4.51.3, IndicTransToolkit 1.1.1, numpy 2.2.6, sentencepiece 0.2.1 |
| Model reference | `ai4bharat/indictrans2-indic-indic-dist-320M`, revision `ffb7582b6d43791f1fb26b2153fc065f2e9ea575` |

The CPU runtime and full [63-package version freeze](../requirements/model-cpu-py312.lock.txt) were successfully tested with the real checkpoint. No dependency/model-code compatibility workaround was needed. The existing source checkout is editable-installed in Linux; no competing copy was created. Both Windows Python 3.14.7/.venv and Ubuntu system Python 3.14.4 remain unchanged. No AI dependencies were installed into Windows.

## Start the integrated text server

From PowerShell:

```powershell
wsl -d Ubuntu --exec bash /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/run_wsl_text_server.sh
```

Open [the text interface](http://127.0.0.1:5055/). If it is already running, use the existing instance. The helper sets the existing model directory, explicit model-code trust, CPU, offline Hub access, four OMP/MKL threads and no reload/debug. It binds only `127.0.0.1:5055`. This is a local development server, not deployment. Ctrl+C stops a server launched in your terminal.

The first valid translation loads a model; later calls reuse that instance under a lock. The source/translated text fields and original styling are retained. Record/confirm/playback remain disabled. By default, with no model directory configured, Flask still serves the inactive scaffold and the API reports an unavailable provider rather than a fabricated translation.

For equivalent manual configuration in Ubuntu, set `BHASHA_MODEL_DIR` to the snapshot, `BHASHA_TRUST_MODEL_CODE=1`, `BHASHA_MODEL_DEVICE=cpu`, `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `OMP_NUM_THREADS=4` and `MKL_NUM_THREADS=4`, then run the same model Python with `-m flask --app bhasha_bridge:create_app run --host 127.0.0.1 --port 5055 --no-reload`. Do not enable the reloader or multiple model worker processes casually on this RAM budget.

## CLI translations in both directions

These commands use local weights only:

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python -m bhasha_bridge.translate --model-dir /home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 --trust-model-code --source hi --target kn --text 'मुझे दो दिन से बुखार है।'
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python -m bhasha_bridge.translate --model-dir /home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 --trust-model-code --source kn --target hi --text 'ನನಗೆ ಜ್ವರ ಇಲ್ಲ.'
```

Output text is actual model output on stdout; metadata/timings are on stderr. Each separate CLI process loads its own model; a running Flask process or reused adapter loads once. `--text-file` accepts UTF-8 (with/without BOM) if shell encoding is inconvenient. `BHASHA_MODEL_DIR` can provide the path instead of the flag.

## Repeat the fictional diagnostic

This overwrites only the named diagnostic output, not weights or the canonical recorded results:

```powershell
wsl -d Ubuntu --exec env HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts/run_baseline_probes.py --model-dir /home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 --threads 4 --output /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tmp/repeated-probes.json
```

The [14 source probes](../data/templates/baseline_probes.json) are fictional, unverified utterances covering everyday speech, fever/duration, English clinical words, paracetamol, dosage/units/numbers and negation. They contain no gold target translations or real patient records. The runner preserves actual model output and Linux process peak RSS. It is not the later quantitative clinical metric harness.

## Tests

Model-free checks on Linux:

```powershell
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model/bin/python -m unittest discover -s /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tests -v
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model/bin/python -m compileall -q /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/src /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tests /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/scripts
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model/bin/python -m pip check
```

Explicit opt-in integration checks (three tests, no downloads):

```powershell
wsl -d Ubuntu --exec env BHASHA_RUN_MODEL_INTEGRATION=1 BHASHA_TRUST_MODEL_CODE=1 BHASHA_MODEL_DIR=/home/aaditya24004/bhasha-models/indictrans2-320m-ffb7582 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 /home/aaditya24004/.venvs/bhasha-model/bin/python -m unittest discover -s /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/tests/integration -v
```

Default discovery does not include the integration directory. Explicit discovery without the opt-in variable reports skips; opted-in missing/broken weights cause failures. Windows model-free commands remain in the README. The final result was 37 model-free tests passed on both platforms and three real-model integration tests passed in WSL; see [results](BASELINE_RESULTS.md).

## Reproduce the environment only if needed

The current environment and model already exist. These commands are for a new, unused venv, not a request to reinstall now:

```powershell
wsl -d Ubuntu --exec /home/aaditya24004/.local/bin/uv python install 3.12.16
wsl -d Ubuntu --exec /home/aaditya24004/.local/bin/uv venv --python 3.12.16 --seed /home/aaditya24004/.venvs/bhasha-model-reproduce
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model-reproduce/bin/python -m pip install -r /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge/requirements/model-cpu-py312.lock.txt
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model-reproduce/bin/python -m pip install --no-deps -e /mnt/c/Users/acer/OneDrive/Documents/ChatGPT/bhasha_bridge
wsl -d Ubuntu --exec /home/aaditya24004/.venvs/bhasha-model-reproduce/bin/python -m pip check
```

The version freeze specifies CPU torch's official index and includes all installed non-editable packages. It is not a hash-locked build. Official [uv installation](https://docs.astral.sh/uv/getting-started/installation/) and [managed Python](https://docs.astral.sh/uv/guides/install-python/) docs describe the user-local method. Do not replace Ubuntu's Python or activate the Windows venv in Linux.

## Authentication and acquisition record

The user completed Hugging Face login and accepted [the official gated model conditions](https://huggingface.co/ai4bharat/indictrans2-indic-indic-dist-320M), then explicitly approved downloading the checkpoint. No credentials were printed, copied into source, committed or sent to another service. Do not ask the user to paste a token into chat. Offline inference no longer needs a live authenticated request.

The approved download helper is `scripts/download_indictrans2.py --approved`, run with the Linux model Python. It pins the known revision, uses the existing Linux destination/cache, excludes duplicate `.bin` weights and verifies safetensors SHA-256 against Hub metadata. Do not run it merely to start or retest the app. If acquisition is ever genuinely needed again, respect the scope of existing approval and do not fetch a different checkpoint by inference.

The older [initial environment JSON](verification/WSL_ENVIRONMENT_2026-11-22.json) is a historical **pre-authentication** setup snapshot and records 401 at that time; it is not current access status. The successful [download manifest](verification/INDICTRANS2_SNAPSHOT_2026-11-22.json), [real outputs](verification/INDICTRANS2_PROBES_2026-11-22.json), [Windows HTTP/UI evidence](verification/FLASK_HTTP_2026-11-22.json) and [results report](BASELINE_RESULTS.md) establish the completed run.

## Limits and next steps

Native-speaker/clinical review is still pending. These short fictional probes do not establish clinical safety, unseen-term preservation, dialect accuracy or production concurrency/performance. The model has not been healthcare-adapted. Stage 1's real-model gate is met; stop until the user explicitly requests the next stage. No ASR, TTS, glossary, RAG, FHIR, SNOMED or autonomous-agent implementation is authorized by this completion alone.

## Stage 2 extension

Use the same environment, checkpoint and launch command for both modes. No dependency reinstall or additional model is required. See [Stage 2 schema/API/commands](STAGE2_DESIGN.md) and [actual paired results](STAGE2_RESULTS.md). Existing Stage 1 records above remain historical evidence; the latest tests and heuristics are recorded in the Stage 2 report.
