# FEATURES

## movie_keywords

- Accepts a TMDB movie ID as a positional argument.
- Loads movie title, release year, and keyword names from the TMDB API.
- When TMDB provides an IMDb ID, resolves Wikidata and the English Wikipedia article and extracts plot text from a plot-like section (Plot, Synopsis, Summary, and similar headings).
- When a Wikipedia plot is available, extracts KeyBERT theme tags into top-level `tags` and tag-adjacent theme phrases into top-level `themes` (string arrays ranked by relevance).
- `tags` and `themes` are JSON null when no plot is available; empty arrays when plot exists but extraction finds nothing.
- Prints progress lines to stderr while loading TMDB data, resolving Wikipedia, and extracting plot tags and themes.
- Prints the result as indented JSON on stdout, including a nested `wikipedia` object with IMDb URL, Wikidata item ID, article title and URL, and plot text when available.
- `wikipedia` is JSON null when TMDB has no IMDb ID; individual fields within `wikipedia` are null when that step of the chain failed.
- Reads the TMDB API key from the `TMDB_API_KEY` environment variable.
- Docker image and `./script/run.sh` wrapper to run the CLI in a container (build with `./script/build.sh`).
