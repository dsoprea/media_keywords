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
