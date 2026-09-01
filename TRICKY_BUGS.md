# TRICKY_BUGS

Debugging notes for failures caused by external APIs, formats, or tooling—not ordinary logic bugs in this repo.

## Wikipedia plot parse embeds TemplateStyles and section chrome as text

**Symptom:** `wikipedia.plot` starts with `Plot[edit]` and CSS like `.mw-parser-output .hatnote{...}` before the real synopsis.

**Root cause:** The English Wikipedia `action=parse` plot section HTML includes a `<style>` block (TemplateStyles for hatnotes) and `mw-heading` / `mw-editsection` markup around the section title. A naive `HTMLParser` that only collects `handle_data` treats `<style>` body text and `[edit]` link text as content.

**Why it was tricky:** The API returns HTML that looks like article body; the junk is valid DOM nodes, not malformed tags.

**Fix:** Skip `style` and `script` elements, and elements whose `class` is `mw-editsection` or `mw-heading*` when converting parse HTML to plaintext (`wikipedia.py`).

**Prevention:** Unit test with representative Wikipedia section chrome; spot-check long plot sections for CSS or `[edit]` substrings.

**References:** [MediaWiki parse API](https://www.mediawiki.org/wiki/API:Parse); Odyssey (2026 film) plot section on en.wikipedia.org.
