# TRICKY_BUGS

Debugging notes for failures caused by external APIs, formats, or tooling—not ordinary logic bugs in this repo.

## Wikipedia plot parse embeds TemplateStyles and section chrome as text

**Symptom:** `wikipedia.plot` starts with `Plot[edit]` and CSS like `.mw-parser-output .hatnote{...}` before the real synopsis.

**Root cause:** The English Wikipedia `action=parse` plot section HTML includes a `<style>` block (TemplateStyles for hatnotes) and `mw-heading` / `mw-editsection` markup around the section title. A naive `HTMLParser` that only collects `handle_data` treats `<style>` body text and `[edit]` link text as content.

**Why it was tricky:** The API returns HTML that looks like article body; the junk is valid DOM nodes, not malformed tags.

**Fix:** Skip `style` and `script` elements, and elements whose `class` is `mw-editsection` or `mw-heading*` when converting parse HTML to plaintext (`wikipedia.py`).

**Prevention:** Unit test with representative Wikipedia section chrome; spot-check long plot sections for CSS or `[edit]` substrings.

**References:** [MediaWiki parse API](https://www.mediawiki.org/wiki/API:Parse); Odyssey (2026 film) plot section on en.wikipedia.org.

## Wikipedia plot parse collapses paragraph breaks into one block

**Symptom:** `wikipedia.plot` is one long line; `themes` is `[]` for films whose Wikipedia plot has many `<p>` paragraphs (e.g. TMDB `1368337`).

**Root cause:** `_strip_html_to_plaintext` concatenated all `handle_data` text and then ran `re.sub(r"\s+", " ", ...)`, turning newlines and paragraph boundaries into single spaces. The HTML parser also never inserted breaks at `</p>` boundaries.

**Why it was tricky:** Tags still extracted from the full text via KeyBERT, so only the stricter theme phrase step (which needs phrases in multiple pseudo-cues) failed silently.

**Fix:** Emit `\n\n` on block end tags (`p`, `div`, …) and normalize with `_normalize_plot_plaintext`, which collapses whitespace inside paragraphs but preserves `\n\n` between them (`wikipedia.py`).

**Prevention:** Unit test multi-`<p>` HTML; check `len(plot.split("\n\n"))` on long Wikipedia plots.

**References:** `tests/movie_keywords/test_wikipedia.py` (`test_strip_html_to_plaintext_preserves_paragraph_breaks`).

## KeyBERT extract_keywords with candidates only scores tags literal in the plot

**Symptom:** MovieLens `themes` list only tags whose words appear in the Wikipedia plot (e.g. `office`, `life`, `identity`) and misses semantic matches (`fighting the system`, `anti hero`) even with a low `--theme-score-threshold`.

**Root cause:** `KeyBERT.extract_keywords(..., candidates=movielens_tags)` filters candidates with a `CountVectorizer` against the document. Only phrases that occur as n-grams in the plot text are embedded and ranked; the other ~1,100 genome tags never receive a score.

**Why it was tricky:** `extract_keywords` with a candidate list looks like vocabulary matching, but it is still extractive (plot substring gate), not full-catalog semantic matching.

**Fix:** Score MovieLens tags with direct cosine similarity between sentence-transformer embeddings of plot chunks and every tag string (`_score_movielens_candidate_phrases_by_embedding_similarity` in `plot_themes.py`).

**Prevention:** Unit test that MovieLens scoring returns one score per vocabulary tag; do not use `extract_keywords(candidates=…)` for the embedded genome list. Use cosine-similarity scores with default threshold `0.30` (`DEFAULT_THEME_SCORE_THRESHOLD`); plot-derived `--tags ngrams` still uses `DERIVED_THEME_SCORE_THRESHOLD` (`0.12`).

**References:** [KeyBERT candidate documentation](https://maartengr.github.io/KeyBERT/guides/quickstart.html); MovieLens Tag Genome.

## Theme extraction empty at default score threshold

**Symptom:** `themes` is `[]` for both `keybert` and `dependent` on real Wikipedia plots (e.g. TMDB `550`, `1368337`) while `tags` is populated.

**Root cause:** `DEFAULT_THEME_SCORE_THRESHOLD` was `0.35`, but KeyBERT cosine scores for multi-word theme phrases on prose plots typically land near `0.15`–`0.24`. Every phrase was filtered out in `finalize_theme_phrase_score_pairs`. A secondary issue: theme CountVectorizer with `min_df=2` on very short plots (fewer than two paragraphs) could raise `ValueError: After pruning, no terms remain`.

**Why it was tricky:** Synthetic tests mocked KeyBERT scores around `0.8`–`0.9`, so the default threshold looked reasonable in unit tests but not on live plots.

**Fix:** Lower default threshold to `0.12` (`config/plot_themes.py`); retry theme CountVectorizer with `min_df=1` when `min_df=2` pruning removes all terms; return `[]` when both attempts fail; tighten proper-noun detection in `plot_tags.py` to mid-sentence capitalized tokens that never appear lowercase in the plot.

**Prevention:** Integration-style theme tests with realistic KeyBERT score magnitudes (`0.1`–`0.25`); spot-check `themes` length on Fight Club (`550`) after threshold changes.

**References:** `tests/movie_keywords/test_plot_themes.py` (`test_finalize_theme_phrase_score_pairs_keeps_realistic_keybert_scores`).
