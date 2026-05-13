import argparse
import logging
import os
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont


logging.basicConfig(
    level=logging.DEBUG if os.getenv('LOG_LEVEL') == 'DEBUG' else logging.INFO,
    format='[%(asctime)s] %(levelname)s [%(module)s-%(funcName)s()::%(lineno)d] %(message)s',
    datefmt='%d/%b/%Y %H:%M:%S',
)
log = logging.getLogger(__name__)

SCRIPT_DIR = Path(__file__).resolve().parent
SOURCE_IMAGE_PATH = SCRIPT_DIR / 'lib' / 'lincoln_25k.tif'
OUTPUT_IMAGE_EXTENSION = 'tif'
OUTPUT_IMAGE_FORMAT = 'TIFF'
DEMO_ITEM_COUNT = 2
RESOURCE_TYPE = 'images'
TITLE_PADDING = 12


def parse_args() -> argparse.Namespace:
    """
    Parses command-line arguments.
    Called by: main()
    """
    parser = argparse.ArgumentParser(
        description='Creates a three-item BDR Workshop staging demo batch.',
    )
    parser.add_argument(
        '--output-dir',
        required=True,
        type=Path,
        help='Directory where the generated TIFF and MODS files should be written.',
    )
    args = parser.parse_args()
    return args


def build_run_id() -> str:
    """
    Builds a timestamp identifier for filenames generated in one script run.
    Called by: main()
    """
    run_id = datetime.now().strftime('%Y%m%d%H%M%S')
    return run_id


def build_item_base_names(run_id: str) -> list[str]:
    """
    Builds staging-safe base names for demo objects.
    Called by: main()
    """
    base_names = [f'lincoln-demo-{run_id}-{index:02}' for index in range(1, DEMO_ITEM_COUNT + 1)]
    return base_names


def build_item_title(run_id: str, item_number: int) -> str:
    """
    Builds the title used in each demo object's image and MODS.
    Called by: write_demo_item()
    """
    title = f'Lincoln staging demo {run_id} image {item_number}'
    return title


def build_mods_xml(title: str, resource_type: str) -> str:
    """
    Builds minimal MODS XML accepted by the BDR Workshop staging validator.
    Called by: write_demo_item()
    """
    escaped_title = escape(title)
    escaped_resource_type = escape(resource_type)
    xml = f'''<mods:mods xmlns:mods="http://www.loc.gov/mods/v3" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<mods:titleInfo>
  <mods:title>{escaped_title}</mods:title>
</mods:titleInfo>
<mods:typeOfResource authority="primo">{escaped_resource_type}</mods:typeOfResource>
</mods:mods>
'''
    return xml


def write_image_with_title(image_path: Path, title: str) -> None:
    """
    Writes a copy of the source image with the title displayed at the bottom.
    Called by: write_demo_item()
    """
    with Image.open(SOURCE_IMAGE_PATH) as source_image:
        image = source_image.convert('RGB')

    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default()
    text_box = draw.textbbox((0, 0), title, font=font)
    text_width = text_box[2] - text_box[0]
    text_height = text_box[3] - text_box[1]

    rectangle_top = image.height - text_height - (TITLE_PADDING * 2)
    draw.rectangle(
        (0, rectangle_top, image.width, image.height),
        fill=(255, 255, 255),
    )
    draw.text(
        ((image.width - text_width) / 2, rectangle_top + TITLE_PADDING),
        title,
        fill=(0, 0, 0),
        font=font,
    )
    image.save(image_path, format=OUTPUT_IMAGE_FORMAT, compression='raw')


def write_demo_item(output_dir: Path, base_name: str, run_id: str, item_number: int) -> list[Path]:
    """
    Writes one image file and its matching MODS metadata file.
    Called by: create_demo_batch()
    """
    image_path = output_dir / f'{base_name}.{OUTPUT_IMAGE_EXTENSION}'
    mods_path = output_dir / f'{base_name}.mods'
    title = build_item_title(run_id=run_id, item_number=item_number)

    write_image_with_title(image_path=image_path, title=title)
    mods_path.write_text(build_mods_xml(title=title, resource_type=RESOURCE_TYPE), encoding='utf8')

    written_paths = [image_path, mods_path]
    return written_paths


def create_demo_batch(output_dir: Path, run_id: str) -> list[Path]:
    """
    Creates the staging demo files in the requested output directory.
    Called by: main()
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    base_names = build_item_base_names(run_id=run_id)

    written_paths: list[Path] = []
    for item_number, base_name in enumerate(base_names, start=1):
        written_paths.extend(write_demo_item(output_dir=output_dir, base_name=base_name, run_id=run_id, item_number=item_number))

    return written_paths


def main() -> None:
    """
    Runs the staging demo file generator.
    Called by: module guard
    """
    args = parse_args()
    run_id = build_run_id()
    written_paths = create_demo_batch(output_dir=args.output_dir, run_id=run_id)

    log.info('created %s staging demo files in %s', len(written_paths), args.output_dir)
    for path in written_paths:
        print(path)


if __name__ == '__main__':
    main()
