# FEATURES

## media_keywords

- **`media_keywords profanity SRT_FILEPATH`** — detect profanity in a scrubbed SubRip file using better-profanity; prints one JSON object on stdout with **`assessment`** (threshold classifier: `profanity` severity using the same ordinal words as `keywords` content ratings), **`instances`** (per-cue hits: `cue_number`, `start_seconds`, `stop_seconds`, `words`), and **`overview`** (subtitle span, word counts, `profanity_tallies`, and density fields for family-friendliness ranking). Scans cues once with a **tqdm** progress bar on stderr (`cue N`). Pass **`--table`** to print profane cues as a table (`Cue`, `Time Offset`, `Stop`, `Words`) sorted by start offset with `HH:MM:SS.mmm` times instead of JSON. **better-profanity** is a required dependency (`pip install -e .` or `pip install -e ".[dev]"`).
- **`./script/run.sh profanity SRT_FILEPATH`** — same as `profanity` in Docker with SRT bind-mounted read-only.
- **`media_keywords keywords SRT_FILEPATH`** — build contiguous dialogue from a scrubbed SubRip file, upload it plus `asset/tags.txt` as Gemini file attachments, and print a JSON object on stdout with `tags` chosen exclusively from that vocabulary, `themes`, Common Sense Media-style `content_negative` and `content_positive` as lists of `{category, rating, description}` objects (only ratings medium / medium-high / high; CSM 1–5 mapped to low, low-medium, medium, medium-high, high), and the `prompt` string sent to the model.
- Pass **`--imdb-id IMDB_ID`** (`tt…` or digits) to add official `mpaa_rating` and `mpaa_explanation` from IMDb (not LLM-inferred).
- **`--model MODEL_NAME`** overrides the default model for the resolved LLM provider (Gemini default: `gemini-3.8-flash`).
- Requires **`GEMINI_API_SECRET`** in the environment.
- Prints progress to stderr during SRT load, Gemini upload, and response parsing.
- Docker image and `./script/run.sh` wrapper bind-mount the SRT read-only and forward `GEMINI_API_SECRET` from the host (build with `./script/build.sh`).