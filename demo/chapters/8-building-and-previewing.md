---
summary: Choosing which outputs to build, where they go, and the live preview.
---
# Building and previewing

## Outputs

| Name | File in `build/` | Contents |
|---|---|---|
| `md` | `<name>.md` | the whole book in one file |
| `html` | `<name>.html` | the book for a browser |
| `stats` | `<name>-stats.md` | word and page counts |
| `outline` | `<name>-outline.md` | chapters with summaries |
| `notes` | `<name>-notes.md` | your writer’s notes |
| `docx` | `<name>.docx` | the manuscript |

`<name>` is the title in lower case with hyphens, so “My Novel” becomes `my-novel`. Set `name` in `ms.toml` to choose another.

```sh
ms build                # the default set: md, html and stats
ms build docx           # one output
ms build html docx      # several
ms build all            # all six
```

To change the default set, list the outputs in `ms.toml`:

```toml
outputs = ["html", "stats", "outline"]
```

## Previewing

```sh
ms watch
```

`ms watch` builds the HTML, serves it on your computer and prints the address. When you save a chapter, a front or back matter page, your template or `ms.toml`, it rebuilds and the page reloads at the same scroll position. An error, such as two chapters with one number, is printed and the preview keeps running.

| Option | Effect |
|---|---|
| `--open` | open the preview in your browser |
| `--port 9000` | use this port. The default is 8000, or the next free one |
| `--interval 2` | check for changes every 2 seconds. The default is 0.5 |

Name other outputs to have them rebuilt too, as in `ms watch html stats`.

Restart `ms watch` after changing `title`, `name` or `out`. The server keeps serving the file it started with.

The preview is served to your own computer only. To read the book on another device, copy the HTML file to it or put it on a web server.
