# board: a kanban board in the browser

![A board with the columns To do, Doing and Done, and cards with labels and due days](board.png)

Add cards, edit them, drag them around, delete them. One program of four files serves the page and the web API behind it,
and keeps everything in one file.

```
tools/ore build -o board examples/board/*.ore
./board 8080 data examples/board/web          # then open http://127.0.0.1:8080/
```

`data` is the directory for the board, made if it is not there. `examples/board/web` is the page: HTML, CSS and JavaScript
without a framework or a build step. The program reads it when it starts.

| To | Do this |
|---|---|
| add a card | "+ Add a card", type, Enter |
| edit one: title, details, due day, label, column | click it, or focus it and press Enter |
| move one | drag it; or focus it and press Alt with an arrow key; or use "Column", "Move up" and "Move down" in its dialog |
| delete one | "Delete" in its dialog |
| add, rename, move or delete a column | "+ Add a column", the name, the arrows, × (only a column without cards) |
| find cards | type in "Search cards" |

Dragging by touch does not work in every phone browser: the dialog does the same there. What others change shows up within three seconds.

## The API

```
J='Content-Type: application/json'
curl http://127.0.0.1:8080/api/board
curl -H "$J" -d '{"column":1,"title":"Write the manual","due":"2027-03-01","label":"blue"}' http://127.0.0.1:8080/api/cards
curl -H "$J" -X PATCH -d '{"version":1,"title":"Write the whole manual"}' http://127.0.0.1:8080/api/cards/4
curl -H "$J" -d '{"column":3}' http://127.0.0.1:8080/api/cards/4/move
curl -X DELETE http://127.0.0.1:8080/api/cards/4
```

Every change answers with the board as it is afterwards. All of it is described at the head of [3_web.ore](3_web.ore).

## What it promises

- **A change is saved whole.** The file is replaced in one step, so a crash or a power cut leaves the board from before the
  change or after it. The test kills the program while it saves.
- **Nobody overwrites what they have not seen.** An edit names the version of the card it was made from, and is refused if
  somebody changed the card since. The page then shows their changes where you had not typed, and keeps yours where you had.
- **Other web sites cannot reach it.** It listens on this machine only, refuses a request whose `Host` or `Origin` names
  anything else, and takes changes only as JSON.
- **Text is never run.** The page puts what people type into the page as text, and tells the browser to run only its own script.
- **A file that is not a board is never written over.** The program says so and leaves it.
- **Few rights:** after the start it can open files only in the data directory and can make no connection (where Linux can
  enforce that).

## How it works

| File | |
|---|---|
| [1_board.ore](1_board.ore) | columns and cards, what is allowed in them, and the file |
| [2_changes.ore](2_changes.ore) | add, edit, move and delete |
| [3_web.ore](3_web.ore) | the web API, the page, and what is refused |
| [4_main.ore](4_main.ore) | start, and one connection after another |
| `web/` | the page: `index.html`, `style.css`, `app.js`, `icon.svg` |

It answers one connection at a time and reads and writes the whole file for each change, so two changes never overlap. That
suits a person or a small team on one machine, up to the 500 cards and 12 columns it takes. A title has 200 bytes at most,
the details 4000. There are no accounts: whoever can reach the port on this machine can change the board.
