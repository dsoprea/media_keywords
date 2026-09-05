# FEATURES

## movie_keywords

- Accepts a TMDB movie ID as the only positional argument.
- Optional `--theme` flag selects the theme extraction method (`keybert`, default, or `dependent`).
- Optional `--theme-score-threshold` flag sets the minimum relevance score for theme phrases (default `0.01`).
- By default, `themes` are plot multi-word phrases (`--theme-tags ngrams`, scored with `--theme keybert`) while `derived_tags` use spaCy POS tagging and noun phrases.
- Optional `--tags` flag selects top-level `derived_tags`: spaCy POS tagging and noun phrases (`pos_tagging_and_noun_phrases_spacy`, default), plot-derived unigrams (`ngrams`), `movielens`, or embedded reference vocabularies (`harvard_general_inquirer`, `open_images`, `schema_org`, `unesco`). Reference vocabularies are embedded from distilled `reference_vocabularies/*/tags_descriptive.txt` labels.
- Optional `--theme-tags` flag selects theme candidates (default `ngrams`). Embedded vocabulary values score themes by embedding similarity against that vocabulary; `ngrams` uses plot multi-word phrases scored with `--theme` (`keybert` or `dependent`).
- Loads movie title, release year, and TMDB keyword names (`human_keywords`) from the TMDB API.
- When TMDB provides an IMDb ID, resolves Wikidata and the English Wikipedia article and extracts plot text from a plot-like section (Plot, Synopsis, Summary, and similar headings).
- When a Wikipedia plot is available, scores top-level `derived_tags` from `--tags` and `themes` from `--theme-tags` (default plot multi-word phrases). Both fields are emitted as distilled labels: lower-cased, non-alphanumeric characters replaced with spaces, words joined with exactly one space.
- Theme phrase count is driven by the score threshold, not a fixed top-N cap; `derived_tags` are capped at 25 matches.
- `derived_tags` and `themes` are JSON null when no plot is available; empty arrays when plot exists but extraction finds nothing.
- Prints progress lines to stderr while loading TMDB data, resolving Wikipedia, and extracting plot tags and themes.
- Prints the result as indented JSON on stdout, including a nested `wikipedia` object with IMDb URL, Wikidata item ID, article title and URL, and plot text when available.
- `wikipedia` is JSON null when TMDB has no IMDb ID; individual fields within `wikipedia` are null when that step of the chain failed.
- Reads the TMDB API key from the `TMDB_API_KEY` environment variable.
- Docker image and `./script/run.sh` wrapper to run the CLI in a container (build with `./script/build.sh`); Docker image includes the spaCy `en_core_web_sm` model for `dependent` mode.
