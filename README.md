# 5-String Bass Clef Anki Flashcard Generator

Generates single-measure bass clef flashcard SVGs and Anki-ready `anki_import.csv` files for a **5-string, 24-fret electric bass** (sounding **B0** to **G4**, written **B1** to **G5** in standard transposing bass notation). Each card displays a bass clef with a centered quarter note, no time signature, and no closing barline.

## Prerequisites

- **Python 3.10+** (standard library only: `argparse`, `csv`, `re`, `subprocess`, `xml.etree.ElementTree`, `pathlib`)
- **LilyPond 2.24+** with `lilypond` available on your `PATH`
- **Anki Desktop** (for importing CSVs, custom note types, and exporting `.apkg` packages)

## Usage

```bash
# Generate both separate sets (naturals and accidentals)
python generate_bass_cards.py --mode both

# Naturals only
python generate_bass_cards.py --mode naturals

# Accidentals only (sharps and flats)
python generate_bass_cards.py --mode accidentals

# Single combined deck (naturals + sharps + flats)
python generate_bass_cards.py --mode all

# Custom output directory
python generate_bass_cards.py --mode both --out-dir my_bass_decks
```

## Output Structure

Each mode writes under `<out-dir>/<mode>/`:

- `media/*.svg` — Mode-prefixed SVG files (`nat_01_B1.svg`, `acc_01_Cs2.svg`, `all_01_B1.svg`) so multiple decks can share Anki's flat `collection.media` folder without filename collisions.
- `build/` — Intermediate `.ly` and LilyPond-rendered SVG artifacts (cleaned per slug before re-rendering).
- `anki_import.csv` — Two-column CSV (`Front`, `Back`) containing `<img src="...">` and written/sounding pitch labels.

## Key Implementation Details

- **Written pitch octave mapping:** Uses LilyPond's `b,,` for `B1` through `g''` for `G5` so notes render at the true bass clef positions.
- **No measure end barline:** Omits `BarLine` in the `Staff` `\with` block and omits `\bar "|."`.
- **Centered note in a longer staff:** Uses `line-width = 55\mm`, `ragged-right = ##f`, `Clef.space-alist.next-note`, and spacer durations (`s4 {lp_pitch}4 s2`).
- **Cropped & CSS-scalable SVGs:** Runs LilyPond with `-dcrop` (checking `<slug>.cropped.svg`, `<slug>.svg`, and `<slug>-1.svg`) and uses XML parsing (`strip_svg_dimensions`) to strip `width` and `height` from the root `<svg>` element while preserving `viewBox` and child `<rect>`/`<path>` geometry.
- **Optional theoretical spellings:** `B#1` (`bis,,`) is commented out in `NOTES`; uncomment it if you want theoretical boundary spellings included in `accidentals` and `all`.

## Importing into Anki & Styling

1. Copy all generated `*.svg` files from `<out-dir>/<mode>/media/` into your Anki `collection.media` folder.
2. Create a dedicated note type (e.g., `Bass Clef Note`) under **Tools -> Manage Note Types** and add CSS under **Cards... -> Styling**:

```css
.card {
  font-family: Arial, sans-serif;
  text-align: center;
}

img {
  width: 100%;
  max-width: 560px;
  height: auto;
  display: block;
  margin: 0 auto;
}
```

3. Go to **File -> Import**, select `anki_import.csv`, enable **Allow HTML in fields**, and map `Front` and `Back`.

## Exporting a Portable Deck (`.apkg`)

1. Go to **File -> Export**, choose **Anki Deck Package (`.apkg`)**, and select your deck.
2. Enable **Include Media** (and toggle **Include Scheduling Information** as needed).
3. Export. Note types (fields, templates, CSS) travel with the `.apkg`, though re-importing into a profile that already has a note type with the exact same name will reuse the existing note type.
