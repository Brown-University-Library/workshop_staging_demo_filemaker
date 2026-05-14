import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree

from PIL import Image

from main import (
    ALT_TEXT_NOTE_TYPE,
    DEMO_ITEM_COUNT,
    IMAGE_RESOURCE_TYPE,
    OUTPUT_IMAGE_EXTENSION,
    OUTPUT_IMAGE_FORMAT,
    SOURCE_IMAGE_PATH,
    PARENT_RESOURCE_TYPE,
    build_child_base_names,
    build_child_alt_text,
    build_child_title,
    build_abstract,
    build_item_alt_text,
    build_item_base_names,
    build_item_title,
    build_mods_xml,
    build_parent_base_name,
    build_parent_title,
    create_demo_batch,
    validate_xml,
)


class TestMain(unittest.TestCase):
    def get_mods_note_text(self, mods_xml: str) -> str | None:
        """
        Gets the image accessibility note from MODS XML.
        Called by: test methods
        """
        mods_root = ElementTree.fromstring(mods_xml)
        namespace = {'mods': 'http://www.loc.gov/mods/v3'}
        note_text = None
        for note in mods_root.findall('mods:note', namespaces=namespace):
            if note.attrib.get('type') == ALT_TEXT_NOTE_TYPE:
                note_text = note.text
        return note_text

    def get_mods_abstract_text(self, mods_xml: str) -> str | None:
        """
        Gets the abstract from MODS XML.
        Called by: test methods
        """
        mods_root = ElementTree.fromstring(mods_xml)
        namespace = {'mods': 'http://www.loc.gov/mods/v3'}
        abstract_text = mods_root.findtext('mods:abstract', namespaces=namespace)
        return abstract_text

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
        mods_xml = build_mods_xml(title='A & B', resource_type=IMAGE_RESOURCE_TYPE, alt_text='The image description.')
        mods_root = ElementTree.fromstring(mods_xml)
        namespace = {'mods': 'http://www.loc.gov/mods/v3'}

        title = mods_root.findtext('mods:titleInfo/mods:title', namespaces=namespace)
        resource_type = mods_root.findtext('mods:typeOfResource', namespaces=namespace)
        abstract = mods_root.findtext('mods:abstract', namespaces=namespace)
        note_text = self.get_mods_note_text(mods_xml)

        self.assertEqual('A & B', title)
        self.assertEqual(IMAGE_RESOURCE_TYPE, resource_type)
        self.assertEqual('This is the abstract for A & B.', abstract)
        self.assertEqual('The image description.', note_text)

    def test_build_abstract_uses_title(self) -> None:
        """
        Checks that abstract text is built from the MODS title.
        """
        abstract = build_abstract('Lincoln title')

        self.assertEqual('This is the abstract for Lincoln title.', abstract)

    def test_validate_xml_accepts_well_formed_mods(self) -> None:
        """
        Checks that well-formed generated MODS XML passes validation.
        """
        mods_xml = build_mods_xml(title='Title', resource_type=IMAGE_RESOURCE_TYPE, alt_text='The image description.')

        validate_xml(mods_xml)

    def test_validate_xml_rejects_bad_xml(self) -> None:
        """
        Checks that malformed XML raises a useful error.
        """
        with self.assertRaisesRegex(ValueError, 'generated MODS XML is not well formed'):
            validate_xml('<mods:mods><mods:titleInfo></mods:mods>')

    def test_build_item_title_contains_run_id(self) -> None:
        """
        Checks that each demo title includes the run timestamp.
        """
        title = build_item_title(run_id='20260513123456', item_number=2)

        self.assertEqual('Lincoln staging demo 20260513123456 image 2', title)

    def test_build_alt_text_entries_contain_run_id_and_stay_short(self) -> None:
        """
        Checks that MODS note text includes context and stays under 250 characters.
        """
        alt_text_values = [
            build_item_alt_text(run_id='20260513123456', item_number=1),
            build_child_alt_text(run_id='20260513123456', item_number=2),
        ]

        for alt_text in alt_text_values:
            self.assertIn('20260513123456', alt_text)
            self.assertLess(len(alt_text), 250)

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
                mods_xml = mods_path.read_text(encoding='utf8')
                note_text = self.get_mods_note_text(mods_xml)
                abstract_text = self.get_mods_abstract_text(mods_xml)
                title = build_item_title(run_id='20260513123456', item_number=item_number)
                self.assertIn(f'Lincoln staging demo 20260513123456 image {item_number}', mods_xml)
                self.assertEqual(build_abstract(title), abstract_text)
                self.assertEqual(build_item_alt_text(run_id='20260513123456', item_number=item_number), note_text)
                self.assertLess(len(note_text), 250)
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
            self.assertEqual(build_abstract(build_parent_title(run_id='20260513123456')), self.get_mods_abstract_text(parent_mods_xml))
            self.assertIsNone(self.get_mods_note_text(parent_mods_xml))

            for item_number in range(1, DEMO_ITEM_COUNT + 1):
                base_name = f'lincoln-book-20260513123456_{item_number:02}'
                image_path = output_dir / f'{base_name}.{OUTPUT_IMAGE_EXTENSION}'
                mods_path = output_dir / f'{base_name}.mods'
                child_title = build_child_title(run_id='20260513123456', item_number=item_number)

                self.assertTrue(image_path.exists())
                self.assertTrue(mods_path.exists())
                mods_xml = mods_path.read_text(encoding='utf8')
                note_text = self.get_mods_note_text(mods_xml)
                abstract_text = self.get_mods_abstract_text(mods_xml)
                self.assertIn(child_title, mods_xml)
                self.assertEqual(build_abstract(child_title), abstract_text)
                self.assertEqual(build_child_alt_text(run_id='20260513123456', item_number=item_number), note_text)
                self.assertLess(len(note_text), 250)
                self.assertNotEqual(SOURCE_IMAGE_PATH.read_bytes(), image_path.read_bytes())
                with Image.open(image_path) as image:
                    self.assertEqual(OUTPUT_IMAGE_FORMAT, image.format)


if __name__ == '__main__':
    unittest.main()
