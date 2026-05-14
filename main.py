import argparse
import logging
import os
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont


logging.basicConfig(
    level=logging.DEBUG if os.getenv('LOG_LEVEL') == 'DEBUG' else logging.INFO,
    format='[%(asctime)s] %(levelname)s [%(module)s-%(funcName)s()::%(lineno)d] %(message)s',
    datefmt='%d/%b/%Y %H:%M:%S',
)
log = logging.getLogger(__name__)

SCRIPT_DIR = Path(__file__).resolve().parent
SOURCE_IMAGE_PATH = SCRIPT_DIR / 'lib' / 'lincoln_1200px_tall_under_25k.tif'
OUTPUT_IMAGE_EXTENSION = 'tif'
OUTPUT_IMAGE_FORMAT = 'TIFF'
DEMO_ITEM_COUNT = 2
IMAGE_RESOURCE_TYPE = 'images'
PARENT_RESOURCE_TYPE = 'books'
SIMPLE_BATCH_TYPE = 'simple'
PARENT_CHILD_BATCH_TYPE = 'parent-child'
VALID_BATCH_TYPES = (SIMPLE_BATCH_TYPE, PARENT_CHILD_BATCH_TYPE)
TITLE_PADDING = 12
ALT_TEXT_NOTE_TYPE = 'image_accessibility_alt_text'


def parse_args() -> argparse.Namespace:
    """
    Parses command-line arguments.
    Called by: main()
    """
    parser = argparse.ArgumentParser(
        description='Creates a BDR Workshop staging demo batch.',
    )
    parser.add_argument(
        '--output-dir',
        required=True,
        type=Path,
        help='Directory where the generated TIFF and MODS files should be written.',
    )
    parser.add_argument(
        '--type',
        required=True,
        choices=VALID_BATCH_TYPES,
        help='Type of staging demo batch to create.',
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


def build_parent_base_name(run_id: str) -> str:
    """
    Builds the parent FileGroup base name for a parent-child demo batch.
    Called by: create_parent_child_demo_batch()
    """
    base_name = f'lincoln-book-{run_id}'
    return base_name


def build_child_base_names(parent_base_name: str) -> list[str]:
    """
    Builds staging-safe child base names for a parent-child demo batch.
    Called by: create_parent_child_demo_batch()
    """
    base_names = [f'{parent_base_name}_{index:02}' for index in range(1, DEMO_ITEM_COUNT + 1)]
    return base_names


def build_item_title(run_id: str, item_number: int) -> str:
    """
    Builds the title used in each demo object's image and MODS.
    Called by: write_demo_item()
    """
    title = f'Lincoln staging demo {run_id} image {item_number}'
    return title


def build_item_alt_text(run_id: str, item_number: int) -> str:
    """
    Builds image accessibility alt text for a simple demo object.
    Called by: create_simple_demo_batch()
    """
    alt_text = f'Lincoln demo image {item_number} generated for staging batch {run_id}.'
    return alt_text


def build_parent_title(run_id: str) -> str:
    """
    Builds the parent title used in a parent-child demo batch.
    Called by: create_parent_child_demo_batch()
    """
    title = f'Lincoln staging demo {run_id} book'
    return title


def build_child_title(run_id: str, item_number: int) -> str:
    """
    Builds the child title used in each child object's image and MODS.
    Called by: create_parent_child_demo_batch()
    """
    title = f'Lincoln staging demo {run_id} book page {item_number}'
    return title


def build_child_alt_text(run_id: str, item_number: int) -> str:
    """
    Builds image accessibility alt text for a child page demo object.
    Called by: create_parent_child_demo_batch()
    """
    alt_text = f'Lincoln demo book page {item_number} generated for staging batch {run_id}.'
    return alt_text


def build_abstract(title: str) -> str:
    """
    Builds an abstract for a generated MODS record.
    Called by: build_mods_xml()
    """
    abstract = f'This is the abstract for {title}.'
    return abstract


def build_mods_xml(title: str, resource_type: str, alt_text: str | None) -> str:
    """
    Builds minimal MODS XML accepted by the BDR Workshop staging validator.
    Called by: write_image_mods_pair() and create_parent_child_demo_batch()
    """
    escaped_title = escape(title)
    escaped_resource_type = escape(resource_type)
    escaped_abstract = escape(build_abstract(title))
    note_xml = ''
    if alt_text is not None:
        escaped_alt_text = escape(alt_text[:249])
        note_xml = f'<mods:note type="{ALT_TEXT_NOTE_TYPE}">{escaped_alt_text}</mods:note>\n'
    xml = f'''<mods:mods xmlns:mods="http://www.loc.gov/mods/v3" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
<mods:titleInfo>
  <mods:title>{escaped_title}</mods:title>
</mods:titleInfo>
<mods:typeOfResource authority="primo">{escaped_resource_type}</mods:typeOfResource>
<mods:abstract>{escaped_abstract}</mods:abstract>
{note_xml}</mods:mods>
'''
    return xml


def validate_xml(xml: str) -> None:
    """
    Checks that generated XML is well formed.
    Called by: write_mods_file()
    """
    try:
        ElementTree.fromstring(xml)
    except ElementTree.ParseError as error:
        msg = f'generated MODS XML is not well formed: {error}'
        raise ValueError(msg) from error


def write_mods_file(mods_path: Path, title: str, resource_type: str, alt_text: str | None) -> None:
    """
    Writes a MODS file after checking that the generated XML is well formed.
    Called by: write_image_mods_pair() and create_parent_child_demo_batch()
    """
    mods_xml = build_mods_xml(title=title, resource_type=resource_type, alt_text=alt_text)
    validate_xml(mods_xml)
    mods_path.write_text(mods_xml, encoding='utf8')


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


def write_image_mods_pair(output_dir: Path, base_name: str, title: str, alt_text: str) -> list[Path]:
    """
    Writes one image file and its matching MODS metadata file.
    Called by: create_simple_demo_batch() and create_parent_child_demo_batch()
    """
    image_path = output_dir / f'{base_name}.{OUTPUT_IMAGE_EXTENSION}'
    mods_path = output_dir / f'{base_name}.mods'

    write_image_with_title(image_path=image_path, title=title)
    write_mods_file(mods_path=mods_path, title=title, resource_type=IMAGE_RESOURCE_TYPE, alt_text=alt_text)

    written_paths = [image_path, mods_path]
    return written_paths


def create_simple_demo_batch(output_dir: Path, run_id: str) -> list[Path]:
    """
    Creates simple staging demo files in the requested output directory.
    Called by: create_demo_batch()
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    base_names = build_item_base_names(run_id=run_id)

    written_paths: list[Path] = []
    for item_number, base_name in enumerate(base_names, start=1):
        title = build_item_title(run_id=run_id, item_number=item_number)
        alt_text = build_item_alt_text(run_id=run_id, item_number=item_number)
        written_paths.extend(write_image_mods_pair(output_dir=output_dir, base_name=base_name, title=title, alt_text=alt_text))

    return written_paths


def create_parent_child_demo_batch(output_dir: Path, run_id: str) -> list[Path]:
    """
    Creates parent-child staging demo files in the requested output directory.
    Called by: create_demo_batch()
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    parent_base_name = build_parent_base_name(run_id=run_id)
    parent_mods_path = output_dir / f'{parent_base_name}.mods'
    write_mods_file(
        mods_path=parent_mods_path,
        title=build_parent_title(run_id=run_id),
        resource_type=PARENT_RESOURCE_TYPE,
        alt_text=None,
    )

    written_paths: list[Path] = [parent_mods_path]
    child_base_names = build_child_base_names(parent_base_name=parent_base_name)
    for item_number, base_name in enumerate(child_base_names, start=1):
        title = build_child_title(run_id=run_id, item_number=item_number)
        alt_text = build_child_alt_text(run_id=run_id, item_number=item_number)
        written_paths.extend(write_image_mods_pair(output_dir=output_dir, base_name=base_name, title=title, alt_text=alt_text))

    return written_paths


def create_demo_batch(output_dir: Path, run_id: str, batch_type: str) -> list[Path]:
    """
    Creates the requested staging demo files in the requested output directory.
    Called by: main()
    """
    if batch_type == PARENT_CHILD_BATCH_TYPE:
        written_paths = create_parent_child_demo_batch(output_dir=output_dir, run_id=run_id)
    else:
        written_paths = create_simple_demo_batch(output_dir=output_dir, run_id=run_id)

    return written_paths


def main() -> None:
    """
    Runs the staging demo file generator.
    Called by: module guard
    """
    args = parse_args()
    run_id = build_run_id()
    written_paths = create_demo_batch(output_dir=args.output_dir, run_id=run_id, batch_type=args.type)

    log.info('created %s staging demo files in %s', len(written_paths), args.output_dir)
    for path in written_paths:
        print(path)


if __name__ == '__main__':
    main()
