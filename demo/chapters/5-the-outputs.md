---
summary: What each of the five outputs contains, and how to choose which ones to build.
---
# The outputs

## Markdown

`build/<name>.md` is the whole book in one file. It starts with a title block giving the author, the word count and the time of the build. Each chapter follows, preceded by an HTML comment naming its number and file, which makes the long file easy to search. Missing chapters appear as marked placeholders. Front and back matter pages come before and after the chapters.

## HTML

`build/<name>.html` is a single self-contained file, with its styles and scripts inline, so you can email it or put it on any web server. There are three layouts, described in a later chapter. All of them have a light and a dark theme: the page follows your system setting until you press the toggle, and then remembers your choice.

## Stats

`build/<name>-stats.md` is a table with one row per chapter and a total: words and estimated pages, at 250 words to the page. Headings are not counted as words. A book with front or back matter has a row for each of those pages and two totals: the story alone, which is the figure ms quotes everywhere else, and all the text.

## Outline

`build/<name>-outline.md` lists the chapters in order with their summaries. The previous chapter describes it.

## Manuscript

`build/<name>.docx` is a standard-format manuscript, the kind agents and editors expect. It is set in Times New Roman, 12 point, double-spaced, with one-inch margins. The title page has your contact details at the top left, an approximate word count at the top right, and the title and byline centred below. A running header gives your surname, a short title and the page number. Each chapter starts on a new page, about a third of the way down. Straight quotes become curly and `--` becomes an en dash and `---` an em dash, so the file looks right even if your source doesn’t. Placeholders are skipped, with a warning.

A submission usually leaves out the dedication and the like, so the manuscript does too. To include front and back matter, for a proof or a reader’s copy, run `ms build docx --matter` or set `docx_matter = true` in `ms.toml`.

## Choosing outputs

Name the outputs you want, in any combination, or use `all`:

```sh
ms build                # the default set: md, html and stats
ms build docx           # just the manuscript
ms build html docx      # any combination
ms build all            # every output
```

To change what a bare `ms build` makes, set `outputs` in `ms.toml`, for example `outputs = ["md", "html", "docx"]`.
