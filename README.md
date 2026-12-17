# ALE Tattoos: an offline tattoo gallery for your shop

*[Leer en español](README.es.md)*

ALE Tattoos turns a folder of your tattoo designs into **one HTML file** that holds every design. Copy it to a
phone, tablet or computer and open it in a browser. It needs no Internet, no app and no server, so it works in a
shop with no signal and on a USB stick.

It started as the catalog for ALE TATTOS, a small tattoo studio. We cleaned it up so any shop can use it.

![The example gallery on a phone and a computer](docs/screenshots/overview.png)

## What clients and artists get

- **Browse** by category, search by word or design number, sort by featured, number or shuffle.
- **Favorites**: tap the heart. In *Only my favorites* you type the client's name, download the list as a
  `.txt` file with the design numbers, and start a new selection for the next client.
- **Present**: shows only the design, full screen, with the screen kept awake. *Flip* turns it round for the
  person sitting across from you.
- **Zoom and download**: tap a design to see it at full size; save it as a picture.
- **Picks up where you left off** when the file is opened again.
- Works while it loads: big galleries show a progress bar and fill in as they arrive.
- English and Spanish; add another language by copying one file.

## Make your own gallery

You need Python 3.9 or newer and the Pillow library:

```
python -m pip install Pillow
```

1. **Copy the example shop.** Copy the `example-shop` folder and give it your shop's name, for example
   `my-shop`. Delete what's inside `my-shop/designs/`, and delete `ids.json`, `designs.csv` and
   `sources.json` (they describe the example designs).
2. **Put in your designs.** Inside `my-shop/designs/`, make one folder per category, such as `Flowers`,
   `Skulls`, `Lettering`. Put your pictures in them (JPG, PNG or WebP). A number at the start of a folder name
   sets the order and is not shown: `1 Flowers` comes before `2 Skulls`.
   The file name becomes the design's title: `red-rose.jpg` shows as *Red rose*.
3. **Edit `my-shop/shop.json`**: your shop's name, the welcome text, the three short promises under the welcome
   (or none), the colors, and `"language": "en"` or `"es"`. Any text can be written once, or once per language:
   `"name": {"en": "BLACK LINE", "es": "LÍNEA NEGRA"}`.
4. **Build:**

   ```
   python build.py my-shop
   ```

   This writes `my-shop/<YOUR-SHOP>.html`. Add `--lite` for a smaller file for older phones (pictures at 800 px),
   and `--lang es` or `--lang en` for the other language.
5. **Open it on a phone.** Copy the `.html` file to the phone (USB cable, USB stick, Bluetooth or a shared folder).
   On Android, open *Files*, find it, and use *Open with* → *Chrome*. On a computer, double-click it.
   Wait until the copy has finished before opening a large file.

Each design gets a number (for example `D-0012`) that stays the same when you add, move or rename pictures,
so a client's saved list still points to the right designs. The numbers are kept in `my-shop/ids.json`: keep
that file.

### Optional: titles, tags and styles

Add `my-shop/designs.csv` to give designs better titles or search words:

```
file,title,tags,style
1 Flowers/IMG_2041.jpg,Red rose with dagger,rose;dagger;traditional,unisex
2 Skulls/skull3.png,Sugar skull,skull;day of the dead,
```

- `file` is the path inside `designs/`.
- `tags` are extra search words, separated by `;`.
- `style` is optional: `unisex`, `feminine` or `masculine` (or `femenino`, `masculino`). When at least one
  design has a style, the gallery shows *Unisex / Feminine / Masculine* filters; otherwise they are hidden.
- For a second language add columns with the language after a dot: `title.es`, `tags.es`.

Add `my-shop/categories.csv` to name categories differently from their folders, or in two languages:

```
folder,label,label.es
1 Flowers,Flowers and plants,Flores y plantas
```

The same picture in two folders becomes one design in both categories.

### Optional: add a pack of designs from somewhere else

```
python add_packs.py my-shop path/to/pack --name "Pack name" --license "CC0-1.0" --url https://...
```

It copies the pack's pictures into `designs/` (keeping its subfolders as categories, or into `--category`),
skips pictures you already have, turns transparent backgrounds white, and records the pack in `sources.json`.
The gallery's *About* box then lists the pack, its license and a link.

**Only add designs you have the right to use**: your own artwork, artwork you have permission for, or packs
whose license allows copying and sharing (CC0, public domain). A license tag on a download site is not proof:
check where the pictures came from.

## Big galleries

All pictures are stored inside the file, so its size is roughly the size of your pictures. A few hundred phone
photos of drawings can make a file of several hundred MB.

- The build shrinks pictures larger than 2400 px (change `maxImageSide` in `shop.json`).
- `--lite` makes a much smaller file; give both to the shop and use the lite one on older phones.
- On a phone the first opening of a big file can take a minute. The gallery is usable right away and a bar at
  the bottom shows the progress.

## The example shop

`example-shop/` holds 80 designs we are allowed to share:

| Collection | Designs | License |
|---|---|---|
| [InkTrial starter pack](https://huggingface.co/datasets/ipsilondev/inktrial-packs), Ipsilon Developments (drawn by a script) | 58 | CC0 1.0 |
| [Tarot cards of 1909](https://huggingface.co/datasets/inlineresearch/tarot-1909-dataset), drawn by Pamela Colman Smith, major arcana | 22 | Public domain |

Build it with `python build.py example-shop` and open `example-shop/YOUR-STUDIO.html`.

## Files

| Path | What it is |
|---|---|
| `build.py` | Builds the gallery from a shop folder. |
| `add_packs.py` | Adds a pack of designs to a shop folder and records its source and license. |
| `template/gallery.html` | The gallery page, with `{{placeholders}}` the build fills in. |
| `template/locales/en.json`, `es.json` | Every word the gallery shows. Copy one to add a language. |
| `template/fonts/` | Barlow Condensed ExtraBold and its license (SIL Open Font License 1.1). |
| `example-shop/` | A complete shop folder to copy. |
| `tests/smoke.mjs` | Opens a built gallery in headless Chrome, checks it and takes screenshots. |

## Privacy

The gallery never connects to anything. Its page rules forbid network requests. Favorites and the last place
you were are kept only in that browser on that device.

## License

The code and the template are under the [MIT license](LICENSE). The example designs keep their own licenses
(above), and the font is under the SIL Open Font License 1.1 (`template/fonts/OFL.txt`); see [NOTICE.md](NOTICE.md). Your own designs stay
yours: building a gallery with this template does not put them under any license.

Made by [EdgeVenture](https://edgeventure.uk).
