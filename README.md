# movie_keywords

Fetch indexable title, release year, and keyword data for a TMDB movie and print pretty JSON.

## Install

```bash
cd movie_keywords
pip install -e ".[dev]"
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
movie_keywords 550
```

Example output:

```json
{
  "title": "Fight Club",
  "year": 1999,
  "keywords": [
    "dual identity",
    "support group"
  ],
  "tags": [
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

Plot-derived `tags` and `themes` require KeyBERT (included in the Docker image). First run may download the sentence-transformers embedding model (~90MB).

## Tests

```bash
./script/test.sh
```
