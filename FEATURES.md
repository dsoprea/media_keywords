# FEATURES

## movie_keywords

- **`movie_keywords profanity SRT_FILEPATH`** — detect profanity in a scrubbed SubRip file using better-profanity; prints a JSON object mapping each profane word to its total count on stdout. Scans cues once with a **tqdm** progress bar on stderr (`cue N`). Pass **`--table`** to print profane cues as a table (`Cue`, `Time Offset`, `Stop`, `Words`) sorted by start offset with `HH:MM:SS.mmm` times instead of the word-count JSON. Pass **`--output-path`** to write one JSON object per profane cue (`cue_number`, `start_seconds`, `stop_seconds`, `words`) to `OUTPUT_PATH/profanity.jsonl`. Requires the **`profanity`** optional extra locally (`pip install -e ".[profanity]"`); included in the Docker image.
- **`./script/run.sh profanity SRT_FILEPATH`** — same as `profanity` in Docker with SRT bind-mounted read-only; `--output-path HOST_DIR` bind-mounts the host directory for `profanity.jsonl`.
- **`movie_keywords keywords SRT_FILEPATH`** — build contiguous dialogue from a scrubbed SubRip file, upload it plus `asset/tags.txt` as Gemini file attachments, and print a JSON object on stdout with `tags` chosen exclusively from that vocabulary, `themes`, Common Sense Media-style `content_negative` and `content_positive` as lists of `{category, rating, description}` objects (only ratings medium / medium-high / high; CSM 1–5 mapped to low, low-medium, medium, medium-high, high), and the `prompt` string sent to the model.
- Pass **`--imdb-id IMDB_ID`** (`tt…` or digits) to add official `mpaa_rating` and `mpaa_explanation` from IMDb (not LLM-inferred).
- **`--model MODEL_NAME`** overrides the default model for the resolved LLM provider (Gemini default: `gemini-3.8-flash`).
- Requires **`GEMINI_API_SECRET`** in the environment.
- Prints progress to stderr during SRT load, Gemini upload, and response parsing.
- Docker image and `./script/run.sh` wrapper bind-mount the SRT read-only and forward `GEMINI_API_SECRET` from the host (build with `./script/build.sh`).