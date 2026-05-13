import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from main import (
    DEMO_ITEM_COUNT,
    IMAGE_RESOURCE_TYPE,
    OUTPUT_IMAGE_EXTENSION,
    OUTPUT_IMAGE_FORMAT,
    SOURCE_IMAGE_PATH,
    PARENT_RESOURCE_TYPE,
    build_child_base_names,
    build_child_title,
    build_item_base_names,
    build_item_title,
    build_mods_xml,
    build_parent_base_name,
    build_parent_title,
    create_demo_batch,
)


class TestMain(unittest.TestCase):
    def test_build_item_base_names_returns_two_staging_safe_names(self) -> None:
        """
        Checks that generated base names are unique and staging-safe.
        """
        base_names = build_item_base_names(run_id='20260513123456')

        self.assertEqual(DEMO_ITEM_COUNT, len(base_names))
        self.assertEqual(
            [
                'lincoln-demo-20260513123456-01',
                'lincoln-demo-20260513123456-02',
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
        mods_xml = build_mods_xml(title='A & B', resource_type=IMAGE_RESOURCE_TYPE)
        mods_root = ElementTree.fromstring(mods_xml)
        namespace = {'mods': 'http://www.loc.gov/mods/v3'}

        title = mods_root.findtext('mods:titleInfo/mods:title', namespaces=namespace)
        resource_type = mods_root.findtext('mods:typeOfResource', namespaces=namespace)

        self.assertEqual('A & B', title)
        self.assertEqual(IMAGE_RESOURCE_TYPE, resource_type)

    def test_build_item_title_contains_run_id(self) -> None:
        """
        Checks that each demo title includes the run timestamp.
        """
        title = build_item_title(run_id='20260513123456', item_number=2)

        self.assertEqual('Lincoln staging demo 20260513123456 image 2', title)

    def test_build_parent_child_names_returns_valid_staging_names(self) -> None:
        """
        Checks that parent-child names use only one child underscore.
        """
        parent_base_name = build_parent_base_name(run_id='20260513123456')
        child_base_names = build_child_base_names(parent_base_name=parent_base_name)

        self.assertEqual('lincoln-book-20260513123456', parent_base_name)
        self.assertEqual(
            [
                'lincoln-book-20260513123456_01',
                'lincoln-book-20260513123456_02',
            ],
            child_base_names,
        )
        for child_base_name in child_base_names:
            self.assertEqual(1, child_base_name.count('_'))
            self.assertTrue(child_base_name.rsplit('_', 1)[1].isdigit())

    def test_create_demo_batch_writes_simple_matching_images_and_mods(self) -> None:
        """
        Checks that a demo batch has two TIFF files and two matching MODS files.
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir) / 'demo_batch'

            written_paths = create_demo_batch(output_dir=output_dir, run_id='20260513123456', batch_type='simple')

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

    def test_create_demo_batch_writes_parent_child_images_and_mods(self) -> None:
        """
        Checks that a parent-child demo batch has parent MODS and two child file pairs.
        """
        with tempfile.TemporaryDirectory() as tmp_dir:
            output_dir = Path(tmp_dir) / 'demo_batch'

            written_paths = create_demo_batch(output_dir=output_dir, run_id='20260513123456', batch_type='parent-child')

            self.assertEqual((DEMO_ITEM_COUNT * 2) + 1, len(written_paths))
            parent_mods_path = output_dir / 'lincoln-book-20260513123456.mods'
            parent_mods_xml = parent_mods_path.read_text(encoding='utf8')
            self.assertTrue(parent_mods_path.exists())
            self.assertIn(build_parent_title(run_id='20260513123456'), parent_mods_xml)
            self.assertIn(PARENT_RESOURCE_TYPE, parent_mods_xml)

            for item_number in range(1, DEMO_ITEM_COUNT + 1):
                base_name = f'lincoln-book-20260513123456_{item_number:02}'
                image_path = output_dir / f'{base_name}.{OUTPUT_IMAGE_EXTENSION}'
                mods_path = output_dir / f'{base_name}.mods'
                child_title = build_child_title(run_id='20260513123456', item_number=item_number)

                self.assertTrue(image_path.exists())
                self.assertTrue(mods_path.exists())
                self.assertIn(child_title, mods_path.read_text(encoding='utf8'))
                self.assertNotEqual(SOURCE_IMAGE_PATH.read_bytes(), image_path.read_bytes())
                with Image.open(image_path) as image:
                    self.assertEqual(OUTPUT_IMAGE_FORMAT, image.format)


if __name__ == '__main__':
    unittest.main()
