"""Make the PRIVILEGED dev diagnostics index the sonar tables by the likelihood codes when the sensors module defines
them (the lit_near model); unchanged behaviour otherwise. Usage: python dev_diag_patch.py <repository root>."""
from pathlib import Path
import sys

PATH = Path(sys.argv[1]) / "experiments" / "stage_9_integrated_dev_diagnostics.py"
EDITS = [
    ('''from src.underwater_world_sensors import intensity_bins
''',
     '''from src import underwater_world_sensors as sensor_model
from src.underwater_world_sensors import intensity_bins
''',),
    ('''NEAR = 2                      # lit pixels within this Chebyshev distance of an observed pixel are "lit_near"
''',
     '''NEAR = 2                      # lit pixels within this Chebyshev distance of an observed pixel are "lit_near"
# the sonar tables' code axis: the likelihood codes when the model defines them (lit_near), else the region codes
TABLE_CODES = getattr(sensor_model, "LIKELIHOOD_CODES", REGION_NAMES)


def table_codes(codes):
    return sensor_model.likelihood_codes(codes) if hasattr(sensor_model, "likelihood_codes") else codes
''',),
    ('''    names = list(REGION_NAMES)
    out = {}''',
     '''    names = list(TABLE_CODES)
    out = {}''',),
    ('''                codes = engine.regions(occ).reshape(2, -1)''',
     '''                codes = table_codes(engine.regions(occ)).reshape(2, -1).astype(np.int64)''',),
    ('''            log_p = table.log_p[band.ravel(), codes[t].ravel()]                  # [pixels, bins]''',
     '''            log_p = table.log_p[band.ravel(), table_codes(codes[t]).ravel().astype(np.int64)]  # [pixels, bins]''',),
    ('''            "lit_near_distance": NEAR}''',
     '''            "lit_near_distance": NEAR, "table_codes": list(TABLE_CODES)}''',),
]
text = PATH.read_text()
for old, new in EDITS:
    if text.count(old) != 1:
        raise SystemExit(f"expected one match, found {text.count(old)}: {old[:80]!r}")
    text = text.replace(old, new)
PATH.write_text(text)
print("dev diagnostics patched:", PATH)
