# media_keywords

Extract LLM-backed movie tags, themes, and Common Sense Media-style content notes from scrubbed SubRip dialogue.

## Install

```bash
cd media_keywords
pip install -e ".[dev]"
```

Python **3.11+**.

Set a Gemini API key:

```bash
export GEMINI_API_SECRET=your_key_here
```

### Docker

```bash
./script/build.sh
export GEMINI_API_SECRET=your_key_here
./script/run.sh /path/to/scrubbed.srt
./script/run.sh /path/to/scrubbed.srt --imdb-id tt2140479
./script/run.sh profanity /path/to/scrubbed.srt
./script/run.sh assess /path/to/scrubbed.srt /path/to/keywords.json /path/to/profanity.json
./script/run.sh assess /path/to/scrubbed.srt NULL NULL
```

## Usage

```bash
media_keywords keywords SRT_FILEPATH [--imdb-id IMDB_ID] [--model MODEL_NAME]
media_keywords profanity SRT_FILEPATH [--table]
media_keywords assess SRT_FILEPATH KEYWORDS_JSON PROFANITY_JSON
```

**Profanity** scans a scrubbed SubRip file with better-profanity (no Gemini key). Default stdout is one pretty-printed JSON report with **`assessment`** (rule-based severity, including `profanity` on the Common Sense Media ordinal scale), **`overview`** (aggregate tallies and density metrics), and **`instances`** (profane cues); **`--table`** prints profane cues as a human-readable table.

**Assess** reads the same SRT plus saved **`keywords`** and **`profanity`** JSON by default (no Gemini when both paths are files). Pass the literal **`NULL`** for either JSON positional to generate that input in memory from the SRT (`NULL` keywords needs **`GEMINI_API_SECRET`**; `NULL` profanity runs the profanity scan). Stdout is one JSON object with **`assessment`** (`factors` for profanity/violence/sexuality/substances and **`derived.audience`** `children` / `families` / `adults`) and **`metadata`** (topic tallies, readability, child-audience cues, tag hits, temporal metrics). Run keywords and profanity first and redirect stdout to JSON files, or use **`NULL`** when files are not needed.

By default Gemini uses **`gemini-3.8-flash`**. Pass **`--model MODEL_NAME`** to call a different model for the resolved LLM provider.

`SRT_FILEPATH` must be a scrubbed SubRip file. Stdout is a JSON object with `tags` (chosen exclusively from `asset/tags.txt`), `themes`, `content_negative` and `content_positive` as lists of `{category, rating, description}` objects (only ratings medium / medium-high / high), and the `prompt` string sent to Gemini.

Pass **`--imdb-id IMDB_ID`** (`tt…` or digits) to add official `mpaa_rating` and `mpaa_explanation` from IMDb (not LLM-inferred).

Requires **`GEMINI_API_SECRET`** in the environment.

## Tests

```bash
./script/test.sh
```