# Offline Plugwise XML consumer pilot

This independent-of-hardware example uses the published plugwise 1.17.2
package (MIT) and FixtureKit Alpha 9. It exercises the actual
check_heater_central and format_measure utility functions on an authored
synthetic XML document, not a real device response or full integration.

The XML audit verifies reviewed placeholders. The parser checks selection
of the actuator-equipped heater and measurement normalization. FixtureKit
then projects the normalized numbers into a strict synthetic JSON fixture.
Privacy auditing and functional behavior are deliberately separate:
an invalid short_id can leave the parser outcome unchanged while failing
the XML audit. Missing, out-of-policy and nonfinite normalized measurements
are rejected by the synthetic fixture policy, not necessarily by Plugwise.
The numeric bounds are test conventions, not device specifications.

The synthetic measurement adapter checks the expected type/unit pairs
before invoking the upstream formatter. Duplicate or unknown measurement
types, incompatible units, nested content and missing or nonfinite numeric
text are rejected. Conversion failures become fixed FixtureError messages
without copying raw measurement text. This is adapter-specific validation,
not a change to Plugwise or a general XML schema validator.


Run in an isolated Python 3.13 environment from the repository root:

    python -m pip install --require-hashes --only-binary=:all: -r examples/plugwise-parser/requirements.txt
    python -m unittest discover -s examples/plugwise-parser -v

No device, network calls during the tests, upstream changes or independent
adoption are claimed. The separate optional dependency lock does not
change Core runtime dependencies or the accepted Studio catalog. This
local Alpha 9 migration audited all 17 installed packages with zero
known advisories. The point-in-time scan does not establish security or device
compatibility.
