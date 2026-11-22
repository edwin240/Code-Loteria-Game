from __future__ import annotations

import random
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pillow_avif  # Registers AVIF support with Pillow.
import pillow_heif  # Registers HEIC/HEIF support with Pillow.
from PIL import Image, ImageOps
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.pagesizes import landscape, letter
from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader


ROOT = Path(__file__).resolve().parent
PHOTOS_DIR = ROOT / "Photos"
OUTPUT_PDF = ROOT / "Loteria_Arevalo_26_Boards.pdf"
CARD_INDEX_PDF = ROOT / "Loteria_Arevalo_Card_Index.pdf"
BOARD_WIDTH = 5.5 * inch
BOARD_HEIGHT = 8.5 * inch
PAGE_WIDTH, PAGE_HEIGHT = landscape(letter)
BOARD_COUNT = 26
TILES_PER_BOARD = 16
RANDOM_SEED = 240526
BEIGE = HexColor("#FFFFFF")
CREAM = HexColor("#FFFFFF")
CLASSIC_RED = HexColor("#9E2F2F")
DARK_BROWN = HexColor("#3A2820")

# Sorted photo filenames receive universal calling-card numbers 1 through 66.
# Values below move the visible subject lower or higher in the crop.
CROP_OFFSETS = {
    "EL VESTIDO.png": (0.5, 0.30),
    "LA ENOJADA.png": (0.5, 0.30),
    "EL MARERO.heic": (0.5, 0.30),
    "LAS UÑAS.png": (0.5, 0.18),
    "EL DOMINICANO.png": (0.5, 0.30),
    "EL TOILET.heic": (0.5, 0.70),
    "El BORRACHO.jpg": (0.5, 0.70),
}


def clean_title(filename: str) -> str:
    title = Path(filename).stem
    title = title.replace("_", " ")
    title = re.sub(r"\s+", " ", title).strip()
    return title


def load_and_crop(image_path: Path, target_width: int, target_height: int) -> Image.Image:
    with Image.open(image_path) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
        center = CROP_OFFSETS.get(image_path.name, (0.5, 0.5))
        image = ImageOps.fit(
            image,
            (target_width, target_height),
            method=Image.Resampling.LANCZOS,
            centering=center,
        )
        return image.copy()


def title_font_size(title: str, max_width: float) -> tuple[int, str]:
    approximate_chars = int(max_width / 4.2)
    if len(title) <= approximate_chars:
        return 7, title
    for font_size in (7, 6, 5):
        approximate_chars = int(max_width / (font_size * 0.58))
        if len(title) <= approximate_chars:
            return font_size, title
    midpoint = len(title) // 2
    split_at = title.rfind(" ", 0, midpoint + 1)
    if split_at < 1:
        split_at = midpoint
    return 5, title[:split_at].strip() + "\n" + title[split_at:].strip()


def draw_wrapped_title(pdf: canvas.Canvas, title: str, x: float, y: float, width: float) -> None:
    font_size, formatted = title_font_size(title, width)
    pdf.setFillColor(DARK_BROWN)
    pdf.setFont("Helvetica-Bold", font_size)
    lines = formatted.split("\n")
    line_height = font_size + 1
    first_y = y + (len(lines) - 1) * line_height / 2
    for line in lines:
        pdf.drawCentredString(x + width / 2, first_y, line)
        first_y -= line_height


def draw_board(
    pdf: canvas.Canvas,
    board_x: float,
    board_y: float,
    board_number: int,
    photos: list[tuple[Path, str, int]],
    temp_dir: Path,
) -> None:
    pdf.setFillColor(BEIGE)
    pdf.setStrokeColor(DARK_BROWN)
    pdf.setLineWidth(2)
    pdf.rect(board_x, board_y, BOARD_WIDTH, BOARD_HEIGHT, fill=1, stroke=1)
    pdf.setLineWidth(0.8)
    pdf.setStrokeColor(CLASSIC_RED)
    pdf.rect(
        board_x + 0.10 * inch,
        board_y + 0.10 * inch,
        BOARD_WIDTH - 0.20 * inch,
        BOARD_HEIGHT - 0.20 * inch,
        fill=0,
        stroke=1,
    )

    header_height = 0.66 * inch
    header_bottom = board_y + BOARD_HEIGHT - header_height
    pdf.setFillColor(CREAM)
    pdf.setStrokeColor(DARK_BROWN)
    pdf.setLineWidth(1)
    pdf.rect(
        board_x + 0.18 * inch,
        header_bottom + 0.12 * inch,
        BOARD_WIDTH - 0.36 * inch,
        header_height - 0.20 * inch,
        fill=1,
        stroke=1,
    )
    pdf.setFillColor(DARK_BROWN)
    pdf.setFont("Times-Bold", 16)
    pdf.drawCentredString(
        board_x + BOARD_WIDTH / 2,
        board_y + BOARD_HEIGHT - 0.40 * inch,
        "LOTERIA AREVALO",
    )

    pdf.setFont("Helvetica-Bold", 9)
    pdf.setFillColor(CLASSIC_RED)
    pdf.drawRightString(
        board_x + BOARD_WIDTH - 0.22 * inch,
        board_y + BOARD_HEIGHT - 0.38 * inch,
        f"{board_number}",
    )

    grid_left = board_x + 0.18 * inch
    grid_right = board_x + BOARD_WIDTH - 0.18 * inch
    grid_bottom = board_y + 0.18 * inch
    grid_top = board_y + BOARD_HEIGHT - header_height
    grid_width = grid_right - grid_left
    grid_height = grid_top - grid_bottom
    gap = 0.08 * inch
    tile_width = (grid_width - 3 * gap) / 4
    tile_height = (grid_height - 3 * gap) / 4
    caption_height = 0.24 * inch

    for index, (photo_path, title, card_number) in enumerate(photos):
        row = index // 4
        column = index % 4
        tile_x = grid_left + column * (tile_width + gap)
        tile_y = grid_top - (row + 1) * tile_height - row * gap

        pdf.setFillColor(CREAM)
        pdf.setStrokeColor(DARK_BROWN)
        pdf.setLineWidth(0.8)
        pdf.rect(tile_x, tile_y, tile_width, tile_height, fill=1, stroke=1)

        photo_height = tile_height - caption_height
        photo_width = tile_width
        temp_path = temp_dir / f"{board_number:02d}_{index:02d}.jpg"
        cropped = load_and_crop(photo_path, 900, 900)
        cropped.save(temp_path, "JPEG", quality=92, optimize=True)

        pdf.drawImage(
            ImageReader(str(temp_path)),
            tile_x,
            tile_y + caption_height,
            width=photo_width,
            height=photo_height,
            preserveAspectRatio=False,
            anchor="c",
        )

        badge_size = 0.19 * inch
        pdf.setFillColor(CLASSIC_RED)
        pdf.setStrokeColor(white)
        pdf.setLineWidth(0.5)
        pdf.circle(
            tile_x + badge_size * 0.68,
            tile_y + tile_height - badge_size * 0.68,
            badge_size * 0.52,
            fill=1,
            stroke=1,
        )
        pdf.setFillColor(white)
        pdf.setFont("Helvetica-Bold", 5)
        pdf.drawCentredString(
            tile_x + badge_size * 0.68,
            tile_y + tile_height - badge_size * 0.68 - 1.8,
            str(card_number),
        )
        draw_wrapped_title(pdf, title, tile_x, tile_y + 0.095 * inch, tile_width)


def main() -> None:
    pillow_heif.register_heif_opener()

    photo_records = [
        (path, clean_title(path.name))
        for path in sorted(PHOTOS_DIR.iterdir(), key=lambda p: p.name.lower())
        if path.is_file()
    ]
    if len(photo_records) < TILES_PER_BOARD:
        raise RuntimeError(
            f"Only {len(photo_records)} photos are available; {TILES_PER_BOARD} are required."
        )
    photos = [
        (path, title, card_number)
        for card_number, (path, title) in enumerate(photo_records, start=1)
    ]

    randomizer = random.Random(RANDOM_SEED)
    boards: list[list[tuple[Path, str, int]]] = []
    for _ in range(BOARD_COUNT):
        boards.append(randomizer.sample(photos, TILES_PER_BOARD))

    pdf = canvas.Canvas(str(OUTPUT_PDF), pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    pdf.setTitle("Loteria Arevalo - 26 Boards")

    with TemporaryDirectory(prefix="loteria_") as temp_directory:
        temp_dir = Path(temp_directory)
        for sheet_index in range(0, BOARD_COUNT, 2):
            for panel_index, board in enumerate(boards[sheet_index : sheet_index + 2]):
                board_number = sheet_index + panel_index + 1
                board_x = panel_index * BOARD_WIDTH
                draw_board(
                    pdf,
                    board_x,
                    (PAGE_HEIGHT - BOARD_HEIGHT) / 2,
                    board_number,
                    board,
                    temp_dir,
                )
            pdf.showPage()

    pdf.save()

    index = canvas.Canvas(str(CARD_INDEX_PDF), pagesize=(PAGE_WIDTH, PAGE_HEIGHT))
    index.setTitle("Loteria Arevalo - Universal Card Index")
    index_left = 0.35 * inch
    index_top = PAGE_HEIGHT - 0.35 * inch
    index_gap = 0.10 * inch
    index_columns = 4
    index_rows = 4
    index_header = 0.55 * inch
    index_width = (PAGE_WIDTH - 2 * index_left - (index_columns - 1) * index_gap) / index_columns
    index_height = (
        PAGE_HEIGHT - 2 * index_left - index_header - (index_rows - 1) * index_gap
    ) / index_rows

    with TemporaryDirectory(prefix="loteria_index_") as temp_directory:
        temp_dir = Path(temp_directory)
        for page_start in range(0, len(photos), index_columns * index_rows):
            index.setFillColor(BEIGE)
            index.rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT, fill=1, stroke=0)
            index.setFillColor(DARK_BROWN)
            index.setFont("Times-Bold", 16)
            index.drawCentredString(PAGE_WIDTH / 2, PAGE_HEIGHT - 0.28 * inch, "LOTERIA AREVALO - CARD INDEX")

            page_records = photos[page_start : page_start + index_columns * index_rows]
            for index_position, (photo_path, title, card_number) in enumerate(page_records):
                column = index_position % index_columns
                row = index_position // index_columns
                tile_x = index_left + column * (index_width + index_gap)
                tile_y = index_top - index_header - (row + 1) * index_height - row * index_gap
                index.setFillColor(CREAM)
                index.setStrokeColor(DARK_BROWN)
                index.setLineWidth(0.8)
                index.rect(tile_x, tile_y, index_width, index_height, fill=1, stroke=1)

                caption_height = 0.28 * inch
                image_height = index_height - caption_height
                temp_path = temp_dir / f"index_{card_number:03d}.jpg"
                cropped = load_and_crop(photo_path, 600, 600)
                cropped.save(temp_path, "JPEG", quality=90, optimize=True)
                index.drawImage(
                    ImageReader(str(temp_path)),
                    tile_x,
                    tile_y + caption_height,
                    width=index_width,
                    height=image_height,
                    preserveAspectRatio=False,
                    anchor="c",
                )

                badge_size = 0.20 * inch
                index.setFillColor(CLASSIC_RED)
                index.setStrokeColor(white)
                index.circle(
                    tile_x + badge_size,
                    tile_y + index_height - badge_size,
                    badge_size * 0.58,
                    fill=1,
                    stroke=1,
                )
                index.setFillColor(white)
                index.setFont("Helvetica-Bold", 6)
                index.drawCentredString(
                    tile_x + badge_size,
                    tile_y + index_height - badge_size - 2,
                    str(card_number),
                )
                draw_wrapped_title(index, title, tile_x, tile_y + 0.11 * inch, index_width)

            index.showPage()

    index.save()
    print(f"Created {OUTPUT_PDF}")
    print(f"Created {CARD_INDEX_PDF}")
    print(f"Sheets: {(BOARD_COUNT + 1) // 2}")
    print(f"Photos available: {len(photos)}")


if __name__ == "__main__":
    main()
