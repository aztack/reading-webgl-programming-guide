import assert from "node:assert/strict";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { clientToClipSpace } = require("./colored_points.js");

// 1. Verify non-square 480x360 canvas corners & center (fixes Listing 2.7 swapped width/height bug on P.51)
const rect = { left: 20, top: 40 };
const center = clientToClipSpace(20 + 240, 40 + 180, rect, 480, 360);
assert.deepEqual([center.clipX, center.clipY], [0, 0]);

const topLeft = clientToClipSpace(20, 40, rect, 480, 360);
assert.deepEqual([topLeft.clipX, topLeft.clipY], [-1, 1]);

const bottomRight = clientToClipSpace(20 + 480, 40 + 360, rect, 480, 360);
assert.deepEqual([bottomRight.clipX, bottomRight.clipY], [1, -1]);

// 2. Verify JS null < 0 pitfall (why getUniformLocation must check !loc rather than loc < 0, Book P.63)
const missingAttrib = -1;
const missingUniform = null;
assert.equal(missingAttrib < 0, true);
assert.equal(missingUniform < 0, false, "null < 0 evaluates to false in JS!");
assert.equal(!missingUniform, true);

console.log("Ch02 lab verification passed: non-square clip-space transform + null/attrib checks OK");
