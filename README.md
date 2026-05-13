# BDR Workshop Staging Demo Script

Creates a small batch of files for demonstrating the BDR Workshop staging upload flow.

Each run writes three independent demo objects into the requested output directory. Every object has:

- one TIFF generated from `lib/lincoln_25k.tif` with the MODS title displayed in the image
- one matching `.mods` metadata file
- dash-separated base filenames with a shared timestamp so repeated demos do not reuse the same filenames
- the same timestamp in each MODS title and image annotation
- no underscores, so the Workshop treats each file pair as a simple object rather than a parent/child object

The generated MODS files include the title and `images` resource type required by the Workshop staging validator.

## Usage

```bash
uv run ./main.py --output-dir /path/to/demo_batch
```

Upload all generated `.tif` and `.mods` files together through the Workshop staging URL endpoint.

## Tests

```bash
uv run ./run_tests.py
```
