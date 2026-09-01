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
  ]
}
```

## Tests

```bash
./script/test.sh
```
