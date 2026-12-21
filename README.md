# Simulation documentation assistant

Ask a question about openEMS or scikit-rf and get a source you can check. The offline mode searches 22 notes adapted from public documentation. Optional retrieval-augmented generation (RAG) passes the strongest match to a local Ollama model. Python attaches the citation.

**Example** — “What is the feed resistance in the patch example?” returns a 50 ohm lumped feed port and links to the [openEMS patch tutorial](https://docs.openems.de/en/latest/python/openEMS/Tutorials/Simple_Patch_Antenna.html).

A 20-question development set checks the answer, source and handling of unsupported questions. One false match shows why a retrieval score alone can be misleading.

![Local retrieval and the measured effect of a weak-match guard](demo.gif)

## Architecture

```mermaid
flowchart TD
    A["22 public documentation notes"] --> B["TF-IDF index"]
    C["Question"] --> D["Cosine similarity"]
    B --> D
    D --> E{"Enough evidence?"}
    E -->|No| F["Abstain"]
    E -->|Yes| G["Best note and source ID"]
    G --> H["Return note or generate locally"]
    H --> I["Attach stored citation"]
    I --> J["Development checks"]
    F --> J
```

## Setup

Use Python 3.12. From the repository root, create a virtual environment and run the test suite. These commands use PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest -v
```

On Linux or macOS use `python3.12 -m venv .venv` and substitute `.venv/bin/python` for `.\.venv\Scripts\python.exe`. Downloads are needed for setup. The default demo needs no API key or model.

```powershell
.\.venv\Scripts\python.exe assistant.py "How do I calculate S11 from voltage waves?"
.\.venv\Scripts\python.exe assistant.py "What is the feed resistance in the patch example?"
.\.venv\Scripts\python.exe evaluate.py
```

Open the citation. Check the original tutorial line that uses `port.uf_ref/port.uf_inc`. The tutorial uses 3.38 for its substrate permittivity. Do not copy that value into a different design without checking its material.

## Reproduce the evaluation

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-eval.txt
.\.venv\Scripts\python.exe evaluate.py --ragas --raw
.\.venv\Scripts\python.exe evaluate.py --ragas
```

| Development check | Raw | With weak-match check |
|---|---:|---:|
| Correct top source for supported questions | 18/18 | 18/18 |
| Expected source in first three candidates | 18/18 | 18/18 |
| Correctly declined unsupported questions | 1/2 | 2/2 |
| Expected text plus source, or correct abstention | 19/20 | 20/20 |

In the raw result, “How do I file a German income tax return?” retrieves an export note through the word “file”. The additional check declines a low-scoring result supported by only one overlapping feature. We designed the check after seeing the failure. These are development results on the same small set, with no live model. They do not measure performance on new questions.

The optional [Ragas](https://github.com/vibrantlabsai/ragas) StringPresence metric checks a lowercased substring. Python separately checks the expected note ID or exact abstention. The basic route uses Python for both. A correct substring can appear inside a wrong sentence. Read the result files in `out/` for counterexamples. The metric measures text overlap and cannot assess faithfulness.

## Add generation

For optional model mode, install [Ollama](https://docs.ollama.com/windows) and start it. Run `ollama pull qwen3:4b` once if your system has sufficient disk space and memory. The client calls the local loopback endpoint. It never falls back to a hosted API. Use only public or synthetic inputs. To select a different local model that supports the same features, set `$env:OLLAMA_MODEL` to its name in PowerShell. The automated model tests use mocked responses. Running a live model is a separate integration check.

```powershell
.\.venv\Scripts\python.exe assistant.py "What is the feed resistance?" --llm
.\.venv\Scripts\python.exe evaluate.py --llm --ragas
```

Inspect the generated answers against the cited passages. Record the model and version. Keep scores for generated text separate from the extractive baseline. The program supplies the citation for the retrieved note. A model can still make an unsupported claim about it.

## Further experiments

1. Read `sources.json` and `notes.txt`. Each pipe-delimited row contains a paraphrased note with a stable ID. The source prefix identifies the manual. The topic field helps retrieval. The questions are stored separately.
2. Follow `retrieve()` in `assistant.py`. TF-IDF gives rare terms more weight. Normalised vectors make the dot product a cosine similarity. Candidate scores measure text overlap, not probability of truth.
3. Add a new paragraph from the linked solver documentation as an original short note. Add a question and a known answer in a separate holdout file. Keep the 20 development questions unchanged. Try unfamiliar paraphrases, plausible but unsupported requests and conflicting units.
4. Only after measuring failures, compare a semantic embedding model or a persistent Chroma index with the same held-out questions and latency measurements.

## Limitations

This is a small hand-built documentation index, with single-note answers and a simple threshold. It has no document crawler, learned embeddings, vector database or conversational memory. It may miss synonyms or select a related but irrelevant note. Treat the manuals linked in `sources.json` as the original evidence.

## Documentation

[openEMS patch tutorial](https://docs.openems.de/en/latest/python/openEMS/Tutorials/Simple_Patch_Antenna.html) · [openEMS API](https://docs.openems.de/en/latest/python/openEMS/openEMS.html) · [scikit-rf Networks](https://scikit-rf.readthedocs.io/en/latest/tutorials/Networks.html)
