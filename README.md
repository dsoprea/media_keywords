# movie_keywords

Extract LLM-backed movie tags, themes, and Common Sense Media-style content notes from scrubbed SubRip dialogue.

## Install

```bash
cd movie_keywords
pip install -e ".[dev,profanity]"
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
./script/run.sh profanity /path/to/scrubbed.srt --output-path ./profanity_output
```

## Usage

```bash
movie_keywords keywords SRT_FILEPATH [--imdb-id IMDB_ID] [--model MODEL_NAME]
movie_keywords profanity SRT_FILEPATH [--table] [--output-path OUTPUT_DIRECTORY_PATH]
```

**Profanity** scans a scrubbed SubRip file with better-profanity (no Gemini key). Default stdout is JSON word counts; **`--table`** prints profane cues; **`--output-path`** writes `profanity.jsonl`.

By default Gemini uses **`gemini-3.8-flash`**. Pass **`--model MODEL_NAME`** to call a different model for the resolved LLM provider.

`SRT_FILEPATH` must be a scrubbed SubRip file. Stdout is a JSON object with `tags` (chosen exclusively from `asset/tags.txt`), `themes`, `content_negative` and `content_positive` as lists of `{category, rating, description}` objects (only ratings medium / medium-high / high), and the `prompt` string sent to Gemini.

Pass **`--imdb-id IMDB_ID`** (`tt…` or digits) to add official `mpaa_rating` and `mpaa_explanation` from IMDb (not LLM-inferred).

Requires **`GEMINI_API_SECRET`** in the environment.

## Tests

```bash
./script/test.sh
```