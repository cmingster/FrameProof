# FP-RATIO — exact crop aspect deviation

For displayed positive pixel width W and height H, and target positive integer ratio A:B, compute the relative error in parts per million as abs(W*B - H*A) * 1000000 / (H*A). The allowed tolerance is a profile integer between zero and 100000 ppm inclusive. If dimension metadata is invalid return INVALID. Compare exactly as rational numbers, not rounded decimal strings. The check passes only if the error is at or below tolerance. This is a chosen delivery contract, not a universal photography quality rule. Minimum dimensions are checked separately; matching the ratio alone does not establish sufficient resolution.

Example: 1800 by 1200 exactly matches 3:2. 1502 by 1000 differs from 3:2 by 4,000/3 ppm, so fails a 1000 ppm tolerance. 1503 by 1000 differs by 2000 ppm, so passes with a 2000 ppm tolerance.
