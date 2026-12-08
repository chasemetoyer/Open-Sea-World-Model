"""The lit_near sonar likelihood code (one bounded change; see research/stage_9_integrated/dev_diagnostics/
sonar_lit_near_criterion.md). Usage: python lit_near_patch.py <repository root>. Exact replacements; fails loudly."""
from pathlib import Path
import sys

ROOT = Path(sys.argv[1])
SENSORS = ROOT / "src" / "underwater_world_sensors.py"
BELIEF = ROOT / "src" / "underwater_world_belief.py"


def apply(path, edits):
    text = path.read_text()
    for old, new in edits:
        count = text.count(old)
        if count != 1:
            raise SystemExit(f"{path.name}: expected exactly one match, found {count}: {old[:90]!r}")
        text = text.replace(old, new)
    path.write_text(text)


apply(SENSORS, [
    # docstring: the observation model
    ('''- The observation is the public max channel of the sonar features (the channel the frozen Stage 8.3 reader thresholds),
  binned (`INTENSITY_EDGES`). The likelihood is a table P(bin | region, range band), fitted on training episodes only,
  one table per pose. Pixels are treated as independent given the regions; the sonar temperature (fitted on validation)
  absorbs the remaining spatial correlation.''',
     '''- The observation is the public max channel of the sonar features (the channel the frozen Stage 8.3 reader thresholds),
  binned (`INTENSITY_EDGES`). The likelihood is a table P(bin | code, range band), fitted on training episodes only,
  one table per pose, over the likelihood codes (`likelihood_codes`): the five region codes with lit pixels within
  LIT_NEAR_DISTANCE of an observed pixel of the same hypothesis split off as `lit_near`. The beam spreads returns into
  the lit pixels next to a surface; with one lit distribution (fitted mostly on far pixels) the truth's own codes were
  2.9 nats per such pixel less likely than expected, and wrong hypotheses won by moving boundaries onto them (a
  PRIVILEGED validation diagnostic, research/stage_9_integrated/dev_diagnostics). Pixels are treated as independent
  given the codes; the sonar temperature (fitted on validation) absorbs the remaining spatial correlation.'''),
    ('''- A hypothesis enters only through its first hits. Two occupancies with the same first hits in every ping get the same
  codes, so exact sonar metamers get bit-identical likelihoods.''',
     '''- A hypothesis enters only through its first hits. Two occupancies with the same first hits in every ping get the same
  region codes, hence the same likelihood codes, so exact sonar metamers get bit-identical likelihoods.'''),
    # constants and the code map, after the intensity bins
    ('''def intensity_bins(features):
    """[T, 64, 64] int8 bin of each pixel's max channel (public sonar features [T, 64, 64, 3])."""
    return np.digitize(np.asarray(features)[..., 1], INTENSITY_EDGES, right=True).astype(np.int8)
''',
     '''def intensity_bins(features):
    """[T, 64, 64] int8 bin of each pixel's max channel (public sonar features [T, 64, 64, 3])."""
    return np.digitize(np.asarray(features)[..., 1], INTENSITY_EDGES, right=True).astype(np.int8)


LIKELIHOOD_CODES = tuple(REGION_NAMES) + ("lit_near",)   # "lit" then means lit farther than LIT_NEAR_DISTANCE
LIT_NEAR = len(REGION_NAMES)
LIT_NEAR_DISTANCE = 2                                     # Chebyshev pixels (fixed on the validation diagnostic)


def likelihood_codes(codes):
    """[..., 64, 64] int8 likelihood codes of region codes [..., 64, 64]: lit pixels within LIT_NEAR_DISTANCE (Chebyshev)
    of an observed pixel of the same image become LIT_NEAR; every other code is unchanged. A function of the region codes
    only, so of the first hits only."""
    codes = np.asarray(codes)
    observed = codes == OBSERVED
    d = LIT_NEAR_DISTANCE
    lead = [(0, 0)] * (codes.ndim - 2)
    padded = np.pad(observed, lead + [(0, 0), (d, d)])
    across = np.zeros_like(observed)
    for k in range(2 * d + 1):
        across |= padded[..., :, k:k + codes.shape[-1]]
    padded = np.pad(across, lead + [(d, d), (0, 0)])
    near = np.zeros_like(observed)
    for k in range(2 * d + 1):
        near |= padded[..., k:k + codes.shape[-2], :]
    out = codes.astype(np.int8, copy=True)
    out[(codes == LIT) & near] = LIT_NEAR
    return out
'''),
    # the table
    ('''    """log P(max-channel intensity bin | region, range band) at one pose: log_p [bands, regions, bins]."""''',
     '''    """log P(max-channel intensity bin | likelihood code, range band) at one pose: log_p [bands, codes, bins]. Every
    method takes region codes and maps them by `likelihood_codes`."""'''),
    ('''        its standard deviation, pixels independent given the regions. band, codes and bins are [64, 64]."""
        log_p = self.log_p[band.ravel(), np.asarray(codes, dtype=np.int64).ravel()]           # [pixels, bins]''',
     '''        its standard deviation, pixels independent given the codes. band, codes (region codes) and bins are [64, 64]."""
        codes = likelihood_codes(codes)
        log_p = self.log_p[band.ravel(), np.asarray(codes, dtype=np.int64).ravel()]           # [pixels, bins]'''),
    ('''        """[bands, regions, regions] Bhattacharyya distance between the bin distributions of two regions in a band."""''',
     '''        """[bands, codes, codes] Bhattacharyya distance between the bin distributions of two likelihood codes in a
        band."""'''),
    ('''        """[T, pixels, regions] log P(the observed bin | region) of every pixel of every ping."""''',
     '''        """[T, pixels, codes] log P(the observed bin | likelihood code) of every pixel of every ping."""'''),
    ('''        r = np.arange(len(REGION_NAMES)).reshape(1, 1, -1)
        return self.log_p[b, r, c]''',
     '''        r = np.arange(len(LIKELIHOOD_CODES)).reshape(1, 1, -1)
        return self.log_p[b, r, c]

    def bin_distribution(self, band, codes):
        """[N, pixels, bins] P(bin | likelihood code) of region codes [N, 64, 64]."""
        codes = likelihood_codes(codes).reshape(len(codes), -1).astype(np.int64)
        return np.exp(self.log_p[band.ravel()[None], codes])

    def flat_codes(self, codes):
        """[N, pixels] int64 likelihood codes of region codes [N, 64, 64]."""
        return likelihood_codes(codes).reshape(len(codes), -1).astype(np.int64)'''),
    ('''    """Counts of (band, region, bin) over the given (training) pings [..., 64, 64], Laplace-smoothed. Returns (table,
    raw counts)."""
    shape = (RANGE_BANDS, len(REGION_NAMES), INTENSITY_BINS)''',
     '''    """Counts of (band, likelihood code, bin) over the given (training) pings [..., 64, 64] (region codes, mapped by
    `likelihood_codes`), Laplace-smoothed. Returns (table, raw counts)."""
    regions = likelihood_codes(regions)
    shape = (RANGE_BANDS, len(LIKELIHOOD_CODES), INTENSITY_BINS)'''),
    ('''    """[N] summed log P(observed bin | region) of hypotheses' codes [N, 64, 64] against one ping's matrix."""
    codes = np.asarray(codes, dtype=np.int64).reshape(len(codes), PIXELS)''',
     '''    """[N] summed log P(observed bin | likelihood code) of hypotheses' region codes [N, 64, 64] against one ping's
    matrix."""
    codes = likelihood_codes(codes).astype(np.int64).reshape(len(codes), PIXELS)'''),
])

apply(BELIEF, [
    ('''                codes = engine.regions(occ).reshape(len(rows), -1).astype(np.int64)
                p = np.exp(table.log_p[engine.band.ravel()[None], codes])                  # [N, pixels, bins]''',
     '''                p = table.bin_distribution(engine.band, engine.regions(occ))               # [N, pixels, bins]'''),
    ('''            distance = self.sensors["tables"][pose].bhattacharyya()                         # [bands, R, R]
            codes = engine.regions(occ).reshape(len(rows), -1).astype(np.int64)            # [K, pixels]''',
     '''            table = self.sensors["tables"][pose]
            distance = table.bhattacharyya()                                                # [bands, C, C]
            codes = table.flat_codes(engine.regions(occ))                                   # [K, pixels]'''),
])
print("lit_near patch applied to", ROOT)
