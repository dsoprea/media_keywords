# TRICKY_BUGS

Debugging notes for failures caused by external APIs, formats, or tooling—not ordinary logic bugs in this repo.

## Plot topic n-grams align only after sklearn stop-word removal

**Symptom:** `topics` includes phrases like `idea mind tragic`, `secrets use dream`, or `mind tragic past` on short Wikipedia plots (e.g. *Inception*).

**Root cause:** `CountVectorizer` n-gram candidates use `stop_words="english"`, which removes words such as `into`, `the`, and `of` before building n-grams. Tokens that are not adjacent in the plot (`idea` … `mind` … `tragic`) become consecutive in the vectorizer vocabulary.

**Why it was tricky:** Each candidate token still passes spaCy POS checks (`idea`, `mind`, and `tragic` are all nouns/adjectives), so validation looked correct even though the phrase never appears in the source text.

**Fix:** Require topic phrases to match a contiguous token sequence in the plot (`phrase_tokens_are_contiguous_in_plot_tokens` in `plot_topics.py`); strip leading possessives from noun chunks; reject edge stop tokens and the weak token `use`.

**Prevention:** Unit test that fails stop-word-stripped false n-grams; spot-check short plots for cross-clause glue phrases.

**References:** scikit-learn `CountVectorizer` `stop_words`; `plot_topics.py`.

## Plot topic candidates from sliding n-grams and partial noun chunks

**Symptom:** Topics look like plot-summary fragments (`crime dynasty transfers`, `nameless insomniac office`, `beautiful stranger`, `math savant`) even after contiguous-token filtering.

**Root cause:** (1) scikit-learn `CountVectorizer` n-grams slide across whole sentences and survive contiguity checks (`dynasty transfers control` is literally in the text). (2) spaCy noun chunks can be long or mis-headed; taking the full 2–3 token window from the chunk start yields casting descriptors instead of thematic heads.

**Why it was tricky:** Each fragment is a real substring with valid POS tags; only the *span selection* (sliding window vs syntactic head, character role vs theme) is wrong.

**Fix:** Build topic candidates only from spaCy noun chunks, emitting 2–3 token phrases anchored on the chunk head; drop the CountVectorizer supplement; reject plot-summary verb lemmas and descriptor/role-shaped phrases; split hyphenated tokens for contiguity matching.

**Prevention:** Head-anchored noun-chunk unit test; spot-check for casting phrases and verb-stuffed trigrams on short plots.

**References:** spaCy `noun_chunks`; `plot_topics.py`.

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

## Themes equal topics or miss the 5–10 target at default threshold

**Symptom:** `themes` is identical to `topics`, or far above/below the intended 5–10 themes, after wiring themes to derive from topic score pairs.

**Root cause:** Two coupled issues. First, `MIN_PARAGRAPH_DOCUMENT_FREQUENCY = 2` in topic CountVectorizer on typical Wikipedia plots (~7–8 paragraphs) yielded only a handful of topic candidates, so no threshold could produce 5–10 themes. Second, `DEFAULT_THEME_SCORE_THRESHOLD = 0.01` let nearly every topic through (themes ≈ topics), while a higher threshold alone on a full topic pool returned dozens of themes per film.

**Why it was tricky:** Threshold tuning on the old sparse topic pool suggested thresholds around `0.12`–`0.35`; after relaxing `min_df` to `1`, KeyBERT topic scores for bigram/trigrams on prose plots often land near `0.25`–`0.45`, so a single static threshold cannot hit 5–10 across films without a cap and minimum backfill.

**Fix:** Set `MIN_PARAGRAPH_DOCUMENT_FREQUENCY = 1` (`config/plot_topics.py`); default `DEFAULT_THEME_SCORE_THRESHOLD = 0.39`; add `DEFAULT_THEME_TARGET_MIN_COUNT = 5` and `DEFAULT_THEME_MAX_COUNT = 10` with `select_theme_phrase_score_pairs_for_target_count` (cap at 10, backfill to 5 from below-threshold validated topics when needed).

**Prevention:** Spot-check `themes` length on Inception (`272`) and a long-plot title after threshold changes; unit tests for cap and minimum backfill in `test_plot_themes.py`.

**References:** `config/plot_themes.py`, `plot_themes.py`, `plot_topics.py`.

## Topics and themes empty on medium-length plots with two KeyBERT chunks

**Symptom:** `derived_tags` is populated but `topics` and `themes` are `[]` on films whose Wikipedia plot splits into exactly two KeyBERT document chunks (e.g. TMDB `272`, Batman Begins).

**Root cause:** `MIN_CHUNK_TOPIC_OCCURRENCES = 2` required a topic to appear in both chunks, but the guard only lowered the requirement when `len(document_chunks) < 2`. With exactly two chunks, no topic could satisfy `min_chunk_occurrences = 2` after merge.

**Fix:** Use `len(document_chunks) <= min_chunk_occurrences` before resetting `min_chunk_occurrences` to `1` in `plot_topics.py`.

**Prevention:** Unit test `test_extract_topics_from_plot_plaintext_returns_topics_when_plot_has_two_chunks`; spot-check TMDB `272` after topic merge changes.

**References:** `plot_topics.py`, `tests/movie_keywords/test_plot_topics.py`.
