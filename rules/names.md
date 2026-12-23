# FP-NAME — portable delivery filename collision

FrameProof is a proposed, explicitly conservative delivery contract, not an operating-system specification. A filename must be a nonempty, non-whitespace string representing a basename; slash, backslash, NUL, dot and dot-dot are invalid. The collision key is Unicode NFC after case folding an NFC-normalized filename. If two or more entries have one collision key, every such entry fails FP-NAME. Otherwise that entry passes. Check all entries together, not just adjacent rows. This detects a class of handoff collisions on differing systems; it does not certify every OS filename restriction.

Example: Café.JPG and Café.jpg collide, even though their encoded bytes and capitalization differ. A single cover.jpg passes.
