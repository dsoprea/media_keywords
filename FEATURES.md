# FEATURES

## movie_keywords

- Optional `--tmdb-backend` selects TMDB as the movie ID backend (default today when omitted; recommended in scripts so a future default backend change does not break integrations).
- Requires at least one repeatable `--id` flag, or whitespace-delimited movie IDs on redirected stdin when `--id` is omitted (stdin must not be a terminal). With `--tmdb-backend` (or the default TMDB backend), IDs are TMDB movie IDs.
- Optional `--theme-score-threshold` flag sets the minimum relevance score when filtering plot topics into themes (default `0.39`; targets 5–10 themes).
- `topics` are KeyBERT bigram/trigram keyphrases from the plot (top 25). `themes` are a threshold-filtered, validated subset of those same topic candidates, capped at 10 and backfilled to 5 when enough topics exist.
- Optional `--tags` flag selects top-level `derived_tags`: spaCy POS tagging and noun phrases (`pos_tagging_and_noun_phrases_spacy`, default), plot-derived unigrams (`ngrams`), `movielens`, or embedded reference vocabularies (`harvard_general_inquirer`, `open_images`, `schema_org`, `unesco`). Reference vocabularies are embedded from distilled `reference_vocabularies/*/tags_descriptive.txt` labels.
- Loads movie title, release year, and TMDB keyword names (`human_keywords`) from the TMDB API.
- When TMDB provides an IMDb ID, resolves Wikidata and the English Wikipedia article and extracts plot text from a plot-like section (Plot, Synopsis, Summary, and similar headings).
- When a Wikipedia plot is available, scores top-level `derived_tags` from `--tags`, extracts `topics` once, then derives `themes` from those topic score pairs (default targets 5–10 themes). All three fields are emitted as distilled labels: lower-cased, non-alphanumeric characters replaced with spaces, words joined with exactly one space.
- Theme phrase count is driven by the score threshold with a default target of 5–10 themes (minimum backfill and maximum cap); `derived_tags` and `topics` are capped at 25 matches.
- `derived_tags`, `themes`, and `topics` are JSON null when no plot is available; empty arrays when plot exists but extraction finds nothing.
- Loads spaCy and KeyBERT once per process, then processes each movie ID in order (fail fast on the first error).
- Prints progress lines to stderr while loading NLP models and each TMDB movie.
- Prints one compact JSON object per movie on stdout (JSONL-style), each line terminated by a newline, including a nested `wikipedia` object with IMDb URL, Wikidata item ID, article title and URL, and plot text when available.
- `wikipedia` is JSON null when TMDB has no IMDb ID; individual fields within `wikipedia` are null when that step of the chain failed.
- Reads the TMDB API key from the `TMDB_API_KEY` environment variable.
- Docker image and `./script/run.sh` wrapper to run the CLI in a container (build with `./script/build.sh`); Docker image includes the spaCy `en_core_web_sm` model for the default `derived_tags` source.
