# movie_keywords

Fetch indexable title, release year, and keyword data for a TMDB movie and print pretty JSON.

## Install

```bash
cd movie_keywords
pip install -e ".[dev]"
python -m spacy download en_core_web_sm
```

Python **3.11+**.

Set a TMDB API key (see [TMDB API settings](https://www.themoviedb.org/settings/api)):

```bash
export TMDB_API_KEY=your_key_here
```

### Docker

```bash
./script/build.sh
export TMDB_API_KEY=your_key_here
./script/run.sh 550
```

## Usage

```bash
movie_keywords <tmdb_id> [--theme METHOD] [--theme-score-threshold FLOAT] [--tags SOURCE] [--theme-tags SOURCE]
```

Optional `--theme` is `keybert` (default) or `dependent` (applies to the default `--theme-tags ngrams` plot phrase themes). `--tags` selects top-level `derived_tags` (default `pos_tagging_and_noun_phrases_spacy`). `--theme-tags` selects theme candidates (default `ngrams`). Use `--theme-tags movielens` for MovieLens embedding match themes.

Example:

```bash
movie_keywords 550
movie_keywords 550 --theme-score-threshold 0.12
movie_keywords 550 --theme dependent
movie_keywords 550 --theme-tags movielens
movie_keywords 550 --tags ngrams --theme-score-threshold 0.4
```

Example output:

```json
{
  "title": "Fight Club",
  "year": 1999,
  "human_keywords": [
    "dual identity",
    "support group"
  ],
  "derived_tags": [
    "violence",
    "identity"
  ],
  "themes": [
    "fight club"
  ],
  "wikipedia": {
    "imdb_id": "tt0137523",
    "imdb_url": "https://www.imdb.com/title/tt0137523/",
    "wikidata_item_id": "Q190050",
    "article_title": "Fight Club (film)",
    "article_url": "https://en.wikipedia.org/wiki/Fight_Club_(film)",
    "plot": "..."
  }
}
```

Plot-derived `derived_tags` and `themes` require KeyBERT (included in the Docker image). First run may download the sentence-transformers embedding model (~90MB). The `dependent` theme method also requires the spaCy `en_core_web_sm` model (included in the Docker image; install locally with `python -m spacy download en_core_web_sm`).

## Tests

```bash
./script/test.sh
```
