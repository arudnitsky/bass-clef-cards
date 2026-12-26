import argparse
import csv
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

# Written pitch range for 5-string, 24-fret bass:
# Sounding B0 -> written B1 (open B string)
# Sounding G4 -> written G5 (G string, 24th fret)
NOTES = [
    ("B1", "b,,"),

    ("B#1", "bis,,"),
    ("C2", "c,"),
    ("Cb2", "ces,"),
    ("C#2", "cis,"),
    ("Db2", "des,"),
    ("D2", "d,"),
    ("D#2", "dis,"),
    ("Eb2", "ees,"),
    ("E2", "e,"),
    ("F2", "f,"),
    ("F#2", "fis,"),
    ("Gb2", "ges,"),
    ("G2", "g,"),
    ("G#2", "gis,"),
    ("Ab2", "aes,"),
    ("A2", "a,"),
    ("A#2", "ais,"),
    ("Bb2", "bes,"),
    ("B2", "b,"),
    ("C3", "c"),
    ("C#3", "cis"),
    ("Db3", "des"),
    ("D3", "d"),
    ("D#3", "dis"),
    ("Eb3", "ees"),
    ("E3", "e"),
    ("F3", "f"),
    ("F#3", "fis"),
    ("Gb3", "ges"),
    ("G3", "g"),
    ("G#3", "gis"),
    ("Ab3", "aes"),
    ("A3", "a"),
    ("A#3", "ais"),
    ("Bb3", "bes"),
    ("B3", "b"),
    ("C4", "c'"),
    ("C#4", "cis'"),
    ("Db4", "des'"),
    ("D4", "d'"),
    ("D#4", "dis'"),
    ("Eb4", "ees'"),
    ("E4", "e'"),
    ("F4", "f'"),
    ("F#4", "fis'"),
    ("Gb4", "ges'"),
    ("G4", "g'"),
    ("G#4", "gis'"),
    ("Ab4", "aes'"),
    ("A4", "a'"),
    ("A#4", "ais'"),
    ("Bb4", "bes'"),
    ("B4", "b'"),
    ("C5", "c''"),
    ("C#5", "cis''"),
    ("Db5", "des''"),
    ("D5", "d''"),
    ("D#5", "dis''"),
    ("Eb5", "ees''"),
    ("E5", "e''"),
    ("F5", "f''"),
    ("F#5", "fis''"),
    ("Gb5", "ges''"),
    ("G5", "g''"),
]

LILYPOND_TEMPLATE = """\\version "2.24.0"
\\paper {{
  indent = 0
  line-width = 35\\mm
  tagline = ##f
  oddFooterMarkup = ##f
  oddHeaderMarkup = ##f
  bookTitleMarkup = ##f
  scoreTitleMarkup = ##f
}}

\\score {{
  \\new Staff \\with {{
    \\remove "Time_signature_engraver"
    \\omit BarLine
  }} {{
    \\clef bass
    \\once \\override Staff.Clef.space-alist.next-note = #'(fixed-space . 1.0)
    s8 {lp_pitch}4 s4
  }}
  \\layout {{
    ragged-right = ##f
    \\context {{
      \\Score
      \\override BarNumber.transparent = ##t
    }}
  }}
}}
"""

NOTE_RE = re.compile(r"^([A-G])([#b]?)(-?\d+)$")

MODE_PREFIX = {
    "naturals": "nat",
    "accidentals": "acc",
    "all": "all",
}


def parse_note_label(label: str) -> tuple[str, str, int]:
    match = NOTE_RE.match(label)
    if not match:
        raise ValueError(f"Invalid note label: {label!r}")
    letter, accidental, octave_str = match.groups()
    return letter, accidental, int(octave_str)


def has_accidental(label: str) -> bool:
    _, accidental, _ = parse_note_label(label)
    return bool(accidental)


def safe_filename(label: str) -> str:
    letter, accidental, octave = parse_note_label(label)
    acc_token = {"": "", "#": "s", "b": "b"}[accidental]
    return f"{letter}{acc_token}{octave}"


def clear_slug_artifacts(build_path: Path, slug: str) -> None:
    for stale in build_path.glob(f"{slug}*"):
        if stale.is_file():
            stale.unlink()


def strip_svg_dimensions(svg_text: str) -> str:
    root = ET.fromstring(svg_text)
    root.attrib.pop("width", None)
    root.attrib.pop("height", None)
    return ET.tostring(root, encoding="unicode")


def build_deck(mode: str, base_out_dir: str) -> None:
    if mode == "naturals":
        selected_notes = [n for n in NOTES if not has_accidental(n[0])]
    elif mode == "accidentals":
        selected_notes = [n for n in NOTES if has_accidental(n[0])]
    elif mode == "all":
        selected_notes = list(NOTES)
    else:
        raise ValueError(f"Unknown mode: {mode}")

    prefix = MODE_PREFIX[mode]
    out_path = Path(base_out_dir) / mode
    media_path = out_path / "media"
    build_path = out_path / "build"
    media_path.mkdir(parents=True, exist_ok=True)
    build_path.mkdir(parents=True, exist_ok=True)

    csv_rows: list[tuple[str, str]] = []
    seen_filenames: set[str] = set()

    for idx, (label, lp_pitch) in enumerate(selected_notes, start=1):
        letter, accidental, octave = parse_note_label(label)
        slug = f"{prefix}_{idx:02d}_{safe_filename(label)}"
        clear_slug_artifacts(build_path, slug)

        ly_file = build_path / f"{slug}.ly"
        ly_file.write_text(LILYPOND_TEMPLATE.format(lp_pitch=lp_pitch), encoding="utf-8")

        subprocess.run(
            [
                "lilypond",
                "-dbackend=svg",
                "-dcrop",
                "-o",
                str(build_path / slug),
                str(ly_file),
            ],
            check=True,
        )

        # Prefer LilyPond's cropped output when -dcrop is enabled
        svg_candidates = [
            build_path / f"{slug}.cropped.svg",
            build_path / f"{slug}.svg",
            build_path / f"{slug}-1.svg",
        ]
        rendered_svg = next((p for p in svg_candidates if p.exists()), None)
        if rendered_svg is None:
            raise FileNotFoundError(f"Expected SVG output for {label} in {build_path}")

        filename = f"{slug}.svg"
        if filename in seen_filenames:
            raise ValueError(f"Duplicate media filename generated: {filename}")
        seen_filenames.add(filename)

        target_svg = media_path / filename
        cleaned_svg = strip_svg_dimensions(rendered_svg.read_text(encoding="utf-8"))
        target_svg.write_text(cleaned_svg, encoding="utf-8")

        sounding_label = f"{letter}{accidental}{octave - 1}"
        front = f'<img src="{filename}">'
        back = f"{label} (written) / {sounding_label} (sounding)"
        csv_rows.append((front, back))

    csv_file = out_path / "anki_import.csv"
    with csv_file.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Front", "Back"])
        writer.writerows(csv_rows)

    print(f"[{mode}] Generated {len(csv_rows)} cards in '{media_path}' and '{csv_file}'.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate bass clef Anki flashcards.")
    parser.add_argument(
        "--mode",
        choices=["naturals", "accidentals", "all", "both"],
        default="both",
        help="Which note sets to generate (default: both separate sets).",
    )
    parser.add_argument(
        "--out-dir",
        default="bass_anki_deck",
        help="Base output directory (default: bass_anki_deck).",
    )
    args = parser.parse_args()

    if args.mode == "both":
        build_deck("naturals", args.out_dir)
        build_deck("accidentals", args.out_dir)
    else:
        build_deck(args.mode, args.out_dir)


if __name__ == "__main__":
    main()
