---
summary: The commands for daily use, namely watch, lint, snapshot and clean.
---
# Day to day

## Watching

```sh
ms watch
```

builds the HTML, serves it on a local port and rebuilds and reloads the page whenever a chapter, a front or back matter page, the template or `ms.toml` changes. It tries port 8000 and uses the next free one if that’s busy. Use `--open` to open the browser for you, `--port` to choose the port and `--interval` to change how often it checks. Change `title`, `name` or `out` and you’ll need to restart it, because the preview server keeps serving the file name it started with. `ms watch` builds only the HTML unless you name other outputs.

## Linting

```sh
ms lint
```

reports problems and exits with status 1 if it finds any, so it works in scripts. It looks for:

- a chapter with nothing in it beyond its heading
- straight and curly quotes mixed in one chapter, or straight quotes in some chapters and curly in others
- a scene break directly under a line of text
- double spaces between words
- straight quotes that could be curled

Quotes and spacing inside code are not counted. `ms lint --fix` curls the straight quotes in your chapter, front and back matter files, leaves frontmatter, code, HTML and link syntax alone, and takes a snapshot first.

## Notes to yourself

A note is a GitHub-style alert at the left margin, with any type you like:

```markdown
> [!TODO]
> Is the storm before or after the funeral?
```

Here are two real ones, which you can see because this demo sets `notes = true`:

> [!NOTE]
> This is a writer’s note. It sits in the margin when the window is wide enough; press `n` to collapse it to a mark.

Notes are left out of every output and the word counts. `ms build --notes` and `ms watch --notes` show them: in the margin of the HTML, or behind a ※ on a narrow screen, and a comment in the manuscript. Set `notes = true` in `ms.toml` to do that every time. `ms build notes` collects them all, with their files and line numbers, into `build/<name>-notes.md`.

> [!TODO]
> A longer note can hold a list:
>
> - anything markdown can do
> - any type you like, not only NOTE and TODO

`ms lint` warns about a `TODO` or `FIXME` left in the text, and about a note inside a list or another quotation, which ms doesn’t recognise and would print.

## Snapshots and cleaning

```sh
ms snapshot
ms clean
```

`ms snapshot` writes a timestamped zip of the whole project folder into `snapshots/`, leaving out the build output, earlier snapshots and the `.git` folder. `ms lint --fix` takes one by itself before it changes your files, and you can take one whenever you like. `ms clean` deletes the build folder, and refuses if `out` points somewhere that would take your own files with it.

## A workflow

The tool works best when writing and building are separate. Write chapters wherever it’s convenient: a phone, a tablet, a synced folder. Sync them to the computer, run `ms watch` to see the whole book come together, and run `ms lint` before sharing. Because nothing but `ms lint --fix` ever modifies your files, there is nothing to conflict with an edit made elsewhere.
