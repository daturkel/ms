---
summary: Install ms, scaffold a book, build it, and find what it made.
---
# Install and a first build

ms needs Python 3.11 or newer. The package is called `ms-manuscript` on PyPI, and the command it installs is `ms`:

```sh
uv tool install ms-manuscript     # or: pipx install ms-manuscript
ms --version
```

To start a book, make a folder and run `ms init` in it:

```sh
mkdir my-novel && cd my-novel
ms init
```

That writes `ms.toml` and a first chapter. `ms.toml` holds the title, taken from the folder name, and every other setting commented out. `chapters/1-first-chapter.md` holds a heading and nothing else. It also makes empty `front/` and `back/` folders, for pages such as a dedication; you can leave them empty. Write something in the chapter, then build:

```sh
ms build
```

A bare `ms build` makes the default outputs: the single markdown file, the HTML book and the stats table. They land in a `build` folder and are named after the book, so a title of “My Novel” gives `build/my-novel.md`, `build/my-novel.html` and `build/my-novel-stats.md`. To choose the name yourself, set `name` in `ms.toml`. This demo does, with `name = "index"`, which is why its page is called `index.html`.

Open the HTML file in a browser and you have a book. The last chapter covers `ms watch`, which rebuilds and reloads the page as you type.
