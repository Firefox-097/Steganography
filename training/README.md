# Experimental red-channel LSB detector

This is a lightweight logistic regression over image LSB statistics trained
from scratch, not the MobileNet/EfficientNet notebooks. The cover images come
from [Caltech-101](https://data.caltech.edu/records/mzrjq-6wc02), whose
published archive MD5 is verified before use. The dataset is not shipped in
this repository; check its terms before reuse.

Images are decoded to RGB and three synthetic stego variants are made by
replacing red-channel LSBs sequentially in the first 0.5%, 5%, and 50% of
pixels. The 96-bit minimum reflects the current app header length. Categories
are split before generation (70 training, 15 validation, 15 test); exact
decoded duplicates are removed across splits. This reduces leakage, but does
not guarantee unrelated photographs are free of near-duplicates. At most 35
photos per category are used.

The threshold was selected on validation data to target 5% clean false alarms.
On the held-out test: 525 clean and 525 stego images per payload level; clean
specificity 96.2%, stego recall 17.7% / 62.7% / 65.0% at 0.5% / 5% / 50%
respectively. A single synthetic gradient clean image also produced a false
alarm, showing these figures do not generalize to every image source. This
is not a detector for arbitrary hiding tools, JPEG embedding, encryption,
or messages that have been resized or recompressed after embedding.

For reproducibility, download the original `caltech-101.zip` to the parent
of the repository directory and run `python training/train_lsb.py` with NumPy
and Pillow installed. The output model and report are written to a sibling
`lsb-experiment` directory; compare the generated JSON with the committed
`backend/lsb_model.json` and `training/evaluation.json`.
