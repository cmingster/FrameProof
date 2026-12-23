# FP-ORIENT-SIZE — orientation-aware minimum pixel dimensions

FrameProof manifest width and height are stored pixel dimensions, not necessarily upright dimensions. Both must be positive integers. The declared orientation is an integer from one through eight using the EXIF orientation convention. Orientations five, six, seven and eight exchange width and height; one through four preserve the dimensions. This concerns sizes only, not mirroring or rendering. If inputs are missing or invalid, return INVALID rather than guessing orientation. Both upright width and upright height must meet the chosen profile's inclusive minimums, or return FAIL.

Example: stored 1200 by 1800 pixels, orientation six, gives displayed 1800 by 1200. For a profile minimum of 1800 by 1200 this passes. The same stored size with orientation one fails. The metadata is supplied in a manifest; actual file headers and image content are not inspected.
