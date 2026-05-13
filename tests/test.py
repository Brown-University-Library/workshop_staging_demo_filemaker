import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from main import (
    DEMO_ITEM_COUNT,
    OUTPUT_IMAGE_EXTENSION,
    OUTPUT_IMAGE_FORMAT,
    RESOURCE_TYPE,
    SOURCE_IMAGE_PATH,
    build_item_base_names,
    build_item_title,
    build_mods_xml,
    create_demo_batch,
)


class TestMain(unittest.TestCase):
    def test_build_item_base_names_returns_three_staging_safe_names(self) -> None:
        """
        Checks that generated base names are unique and staging-safe.
        """
        base_names = build_item_base_names(run_id='20260513123456')

        self.assertEqual(DEMO_ITEM_COUNT, len(base_names))
        self.assertEqual(
            [
                'lincoln-demo-20260513123456-01',
                'lincoln-demo-20260513123456-02',
                'lincoln-demo-20260513123456-03',
            ],
            base_names,
        )
        for base_name in base_names:
            self.assertNotIn('_', base_name)
            self.assertIn('-', base_name)

    def test_build_mods_xml_contains_title_and_resource_type(self) -> None:
        """
        Checks that MODS XML contains a title and valid resource type.
        """
        mods_xml = build_mods_xml(title='A & B', resource_type=RESOURCE_TYPE)
        mods_root = ElementTree.fromstring(mods_xml)
        namespace = {'mods': 'http://www.loc.gov/mods/v3'}

        title = mods_root.findtext('mods:titleInfo/mods:title', namespaces=namespace)
        resource_type = mods_root.findtext('mods:typeOfResource', namespaces=namespace)

        self.assertEqual('A & B', title)
        self.assertEqual(RESOURCE_TYPE, resource_type)

    def test_build_item_title_contains_run_id(self) -> None:
        """
        Checks that each demo title includes the run timestamp.
        """
        title = build_item_title(run_id='20260513123456', item_number=2)

        self.assertEqual('Lincoln staging demo 20260513123456 image 2', title)

    def test_create_demo_batch_writes_matching_images_and_mods(self) -> None:
        """
        Checks that a demo batch has three TIFF files and three matching MODS files.
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir) / 'demo_batch'

            written_paths = create_demo_batch(output_dir=output_dir, run_id='20260513123456')

            self.assertEqual(DEMO_ITEM_COUNT * 2, len(written_paths))
            for item_number in range(1, DEMO_ITEM_COUNT + 1):
                base_name = f'lincoln-demo-20260513123456-{item_number:02}'
                image_path = output_dir / f'{base_name}.{OUTPUT_IMAGE_EXTENSION}'
                mods_path = output_dir / f'{base_name}.mods'

                self.assertTrue(image_path.exists())
                self.assertTrue(mods_path.exists())
                self.assertGreater(image_path.stat().st_size, 0)
                self.assertNotEqual(SOURCE_IMAGE_PATH.read_bytes(), image_path.read_bytes())
                self.assertIn(f'Lincoln staging demo 20260513123456 image {item_number}', mods_path.read_text(encoding='utf8'))
                with Image.open(image_path) as image:
                    self.assertEqual(OUTPUT_IMAGE_FORMAT, image.format)


if __name__ == '__main__':
    unittest.main()
