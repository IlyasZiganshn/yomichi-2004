# Model-local canopy transport: two-stage reproducibility
Credits and the original pre-visibility SHA256 values are retained unchanged as historical adaptation receipts. This derivative only appends a standard glTF UV1 and grayscale ambient-occlusion lookup; no source position, normal, first UV, face, branch, albedo texture, direct sun or scene-wide exposure is changed. Alpha masks are tested when integrating light through each plant, including both sides of leaves. There is no new music, network dependency or runtime shader override.

For a clean rebuild, use the ordinary nature and courtyard authoring recipes first. Arrange the results as RAW/nature/*.glb and RAW/courtyard/*.glb. The 15 canonical input and output checksums, the original creators and the upstream source hashes are stored in asset-lock.json. Then run:

    CANOPY_THREADS=2 python reconstruct.py /absolute/path/to/RAW /absolute/path/to/NEW-DERIVATIVES

Use the resulting same pre-cook GLBs for all three locations: Kitahashi/assets/nature; Kitahashi/assets/courtyard; Kitahashi/courtyard/assets/courtyard. The main district assembly, native optical captures and GPU texture cooking must occur only after updating all three. After native and GPU processing:

    python verify_cook.py /path/to/authoring/kitahashi /path/to/native-bake/optical-lock.json /path/to/sealed-DIST /tmp/visibility-cook-proof.json

This gate independently checks the 15 raw optical-model hashes, pre-cook records and actual shipped decoded GLBs. Different hashes between a genuine GPU-ready derivative and its raw authoring input are expected; compare the correct digest for each stage. It is not a substitute for ordinary traversal, scene lighting review or public hardware testing.
