# ms

[![PyPI - Version](https://img.shields.io/pypi/v/ms-manuscript?color=yellow)](https://pypi.org/project/ms-manuscript/)

Compile a folder of numbered markdown chapters into:

- `build/<name>.md`: one markdown file with a title block
- `build/<name>.html`: the HTML book, in one of three layouts (see Templates)
- `build/<name>-stats.md`: per-chapter and total word and page counts
- `build/<name>-outline.md`: chapters in order with title, file and summary (not built by
  default; add `"outline"` to `outputs` in `ms.toml`, or run `ms build outline`)
- `build/<name>.docx`: a standard-format manuscript (Times 12pt, double-spaced, title page, running header)

`<name>` is `name` from `ms.toml`, or a slug of the title ("My Book" -> `my-book`).

The full manual, built with `ms` itself from [`demo/`](https://github.com/daturkel/ms/tree/main/demo), is at
<https://daturkel.github.io/ms/>.

## Install

Needs Python 3.11+. The package is called `ms-manuscript` on PyPI; the command is `ms`:

```sh
uv tool install ms-manuscript     # or: pipx install ms-manuscript
ms --version
```

From a clone of this repo, with [uv](https://docs.astral.sh/uv/):

```sh
uv tool install .      # puts `ms` on your PATH (add --editable to hack on it)
```

## Use

```sh
mkdir my-novel && cd my-novel
ms init                 # writes ms.toml, chapters/1-first-chapter.md, front/ and back/

ms build                # the default outputs: md html stats
ms build docx           # just the manuscript
ms build outline        # chapters in order with title, file and summary
ms build html docx      # any combination
ms build all            # every output

ms watch                # build the HTML, serve it, rebuild + reload on every change
ms lint                 # report problems; exits 1 if any, not counting your notes
ms lint --fix           # curl straight quotes in the chapters (snapshots first)
ms snapshot             # timestamped zip of the project source
ms clean                # delete the output directory
ms --help
```

Chapters are named `1-foo.md`, `2-bar.md`, ... The number is only for ordering, and may have
gaps; each run of missing numbers becomes one placeholder ("Chapters 3–8", skipped in the
docx). Counting starts at 1; a file numbered 0, such as `0-prologue.md`, goes before chapter 1.
A prologue or epilogue is just a chapter with that heading. Two files with the same number are an error. A chapter's heading is whatever its
`# ` line says, with inline markdown allowed: `# The Lighthouse`, `# 3`, `# Chapter Three`. A
chapter with no `# ` line is unnamed: no heading in any output, but it still starts a new page
or section. Contents lists and the stats table call it "Chapter N". There is deliberately no
chapter-number formatting: write the heading you want.

A chapter file may start with YAML frontmatter, on the very first line:

```markdown
---
summary: Ines finds the lighthouse key and the first locked door.
pov: Ines
---
# The Lighthouse
```

Nothing in it reaches the outputs or the word counts.

`hidden: true` leaves a chapter, or a front or back matter page, out of the HTML, markdown,
manuscript and word counts. The outline and stats still list it, marked as hidden, and `ms lint`
still checks it. Other chapters keep their numbers. Delete the line to bring it back. The outline output (`ms build outline`)
lists each chapter's title, file and `summary` (the opening sentence, in italics, if there isn't
one); other keys are yours to use. `ms lint --fix` leaves the frontmatter alone.

Typography is handled for you: in the HTML and the manuscript, `--` becomes an en dash,
`---` an em dash, `*text*` and `_text_` are italic, and (in the manuscript) straight quotes are curled.

Scene breaks are `---`, `***` or `* * *` on their own line, with a blank line above.

## Writer's notes

A note to yourself is a GitHub-style alert at the left margin. The type is any word you like:

```markdown
> [!TODO]
> Is the storm before or after the funeral?
```

Notes stay out of every output and the word counts. To see them, pass `--notes` to `ms build` or
`ms watch`, or set `notes = true` in `ms.toml`: the HTML puts them in the margin, or collapses
them to a ※ mark that opens them where there is no room (`n` opens or collapses them all), the `.md` keeps them as written, and the manuscript turns them into Word comments.
`ms build notes` writes `build/<name>-notes.md`, every note with its file and line. `ms lint`
warns about each note, without failing because of it, and
warns about a TODO or FIXME left in the text, and about a note inside a list or quote, which is
not recognised.

## Front and back matter

Short pages, such as a dedication or a note about the author, go in `front/` and `back/` beside
`chapters/`, named the same way (`front/1-dedication.md`). The number only orders the files
within a folder. The frontmatter can say what a page is:

```markdown
---
type: epigraph
by: Anne Morrow Lindbergh
---
The sea does not reward those who are too anxious.
```

`type` is `dedication` or `epigraph`; with none, the page is centred as written. `by` is the
attribution under an epigraph. A dedication or epigraph keeps its line breaks as you type them;
a page with no `type` joins wrapped lines, as chapters do.

A page with no `type` may have a `# ` heading, and is then listed in the
contents; dedications and epigraphs are untitled. In the HTML each gets its own page. The `.md` and outline
include them too, and the stats table gives a story total and an all-text total. Word counts
everywhere else are the story alone. The manuscript leaves them out unless you set
`docx_matter = true` or pass `--matter`.

## Config

Settings live in `ms.toml`: title, author, `out` (output directory), `outputs` (what a
bare `ms build` makes), and contact details for the manuscript title page. Command-line
flags such as `--out` and `--chapters` override it.
`template` picks the HTML layout (see below). `ms watch` also watches `ms.toml` and re-reads it
on every rebuild; restart it if you change `title`, `name` or `out`, since the preview server
keeps serving the file name it started with.

## Templates

Set `template` in `ms.toml`:

- `chapters` (default): a contents sidebar and one chapter at a time, with previous/next buttons.
- `scroll`: the whole book on one page, with a sticky contents list that highlights where you are.
- `book`: simulated pages. The text flows into fixed-size pages; wide windows show a two-page
  spread (title page on the right, like a real book), narrow ones a single page. Turn pages with
  the arrow keys, Space, swiping, or the edge buttons. Limits: chapters start on the next page
  (not always a right-hand one), pages have no printed numbers (only a "12-13 / 23" status
  line), and resizing the window re-flows the text, so you keep your chapter but not your line.
- or a path to your own HTML file. It can use these placeholders: `{{title}}`, `{{author}}`,
  `{{toc}}`, `{{chapters}}`, `{{words}}`, `{{pages}}`, `{{built}}`, plus the shared look:
  `{{vars_css}}`, `{{base_css}}`, `{{prose_css}}`, `{{theme_js}}`, `{{theme_button}}`.

All three share the same typography (`templates/shared/prose.css` and `base.css`) and light/dark
palettes (`theme.py`), so changing the style once changes every layout.

## Extras

`extras/typora/` has light and dark Typora themes (`ms.css`, `ms-dark.css`) built from that same
styling, so the editor matches the HTML. They are for Typora 1. Writer's notes are styled too, once
"GitHub Style Alert" is on in Preferences > Markdown; Typora only knows NOTE, TIP, IMPORTANT,
WARNING and CAUTION, so other types look like ordinary quotations there. Copy them into Typora's themes folder (Preferences >
Appearance > Open Theme Folder) and pick them from the Themes menu. They are generated and
committed; after changing a template or palette, run `uv run python scripts/build_extras.py`
(a test fails if they go stale).

## Layout

```
src/ms/
  cli.py          argument parsing and dispatch (the only entry point)
  config.py       ms.toml + flags -> settings; output file naming
  chapters.py     find, load, check and count chapter files
  matter.py       front and back matter pages
  quotes.py       straight -> curly quote logic (used by docx and lint), HTML comments
  ui.py           terminal output (rich) and BuildError
  outputs/        one module per output: md, html, stats, docx; `ms build` lives in __init__,
                  and blocks.py reads markdown for the docx
  lint.py         ms lint
  project.py      ms init, snapshot, clean
  serve.py        ms watch: rebuild on change + live-reload preview server
  theme.py        palettes + the shared CSS/JS fragments the templates use
  templates/      chapters.html, scroll.html, book.html; shared/ holds the common CSS and JS
demo/             the book behind the GitHub Pages site, built with ms (.github/workflows/pages.yml)
scripts/          build_extras.py (+ typora.css): generates extras/ from the templates
extras/           generated Typora themes
tests/            pytest; helpers in conftest.py
```

## Develop

```sh
uv run pytest
uv run ruff check . && uv run ruff format .
uv run ty check
uv run pre-commit install    # once per clone: runs the checks below on every commit
```

The pre-commit hooks are whitespace/TOML/YAML hygiene, `ruff check --fix`, `ruff format` and
`ty check`. ruff and ty run through `uv`, so they use the versions pinned in `uv.lock`.

Everything is type-annotated, enforced by ruff's `ANN` rules in both pre-commit and CI: all
parameters, and any return that carries a value (`-> None` is not required). For types from
lazily imported libraries, use a `TYPE_CHECKING` import and a quoted annotation.

CI (`.github/workflows/ci.yml`) runs the same checks on Python 3.11 to 3.15.

### Releasing

On a clean `main`, bump the version, then publish a GitHub Release whose tag is that version:

```sh
uv version --bump patch         # or minor, major; or `uv version 0.2.0` for an exact version
git commit -am "bump to $(uv version --short)" && git push
gh release create "$(uv version --short)" --generate-notes
```

Publishing the release runs `.github/workflows/release.yml`, which builds the package,
smoke-tests the wheel and the sdist (`tests/smoke_test.py`) and uploads them to PyPI via
trusted publishing.

## License

[MIT](https://github.com/daturkel/ms/blob/main/LICENSE)
