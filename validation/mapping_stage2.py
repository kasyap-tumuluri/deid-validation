"""Machine-readable mirror of docs/SCHEMA_MAPPING_STAGE2.md (the frozen, committed rubric).

Pure tables. No scoring logic, no I/O, no per-corpus forks. This module must stay
identical to the committed doc; the doc is the source of truth, this is its code shadow.

Stage 2 validates the INDIRECT path only (`detect_indirect` rules + `detect_llm`).
"""
from __future__ import annotations

# ---------------------------------------------------------------- our indirect taxonomy
# The union of what the two frozen detectors aim at (SCHEMA_MAPPING_STAGE2.md, preamble).
# Order is fixed and deterministic: it selects the representative type when one de-duped
# value carried several source classes within a document (§d).
TAXONOMY_ORDER = [
    "AGE", "OCCUPATION", "ETHNICITY", "RELIGION", "LOCATION_SIZE",
    "HEALTH_CONDITION", "LIFE_EVENT", "GENERATION", "RARITY", "OTHER_QUASI",
]

# ---------------------------------------------------------------- TAB + Wiki bios (§a)
# Both corpora share the ECHR/TAB annotation schema, so they share one rule.
#
#   identifier_type == "QUASI"    -> candidate indirect gold
#   identifier_type == "DIRECT"   -> loaded as category="direct" (precision protection)
#   identifier_type == "NO_MASK"  -> NOT loaded at all; a prediction overlapping one
#                                    counts as a false positive (strict precision floor)
TAB_QUASI = "QUASI"
TAB_DIRECT = "DIRECT"
TAB_NO_MASK = "NO_MASK"

# QUASI spans whose entity_type is in this set are the demographic / other-characteristic
# quasi-identifiers the detector actually targets. The rest of QUASI (DATETIME, PERSON,
# ORG, LOC, CODE, QUANTITY) is what the LLM prompt explicitly says NOT to return.
# -> QUASI-scoped = gold restricted to these; QUASI-all = every QUASI span. Dual-reported.
TAB_SCOPED_ENTITY_TYPES = frozenset({"DEM", "MISC"})

# Every entity_type observed under identifier_type=QUASI in either corpus (verified on
# disk). Listed so an unseen type raises rather than being silently dropped.
TAB_QUASI_ENTITY_TYPES = frozenset({
    "DEM", "MISC", "DATETIME", "PERSON", "ORG", "LOC", "CODE", "QUANTITY",
})

# For TAB/Wiki the reporting type IS the source entity_type: the rubric requires a full
# per-entity_type breakdown, and mapping DEM/MISC into our taxonomy would destroy exactly
# the distinction the dual-report is auditing. (Recall is type-agnostic regardless.)
#
# Representative-type order (§d): when one de-duped value carried several entity_types
# within a document (e.g. DEM for annotator1, PERSON for annotator4), it reports under the
# first type listed here. Scoped types lead, so a value any annotator called DEM/MISC is
# reported as such — deterministic, and it never changes which values are gold.
TAB_TYPE_ORDER = ["DEM", "MISC", "PERSON", "ORG", "LOC", "DATETIME", "CODE", "QUANTITY"]

# ---------------------------------------------------------------- DialogPII (§a)
# No identifier_type field in the source, so we assign the category. All 19 observed
# source types are listed: an unmapped type must raise, never default.
DIALOGPII_MAP = {
    # -> INDIRECT gold
    "DATETIME_AGE": "AGE",              # age = core quasi-identifier the detector targets
    "PROFESSION": "OCCUPATION",         # professions / employment status
    "MISC": "OTHER_QUASI",              # "any other characteristic that could identify"
    # -> INDIRECT gold, FLAGGED (dual-reported with/without; not headline)
    "PERSON_SOCIAL_RELATION": "OTHER_QUASI",
    # -> direct / non-gold: loaded as category="direct" for precision protection
    "PERSON": None, "PERSON_EMAIL": None,
    "CODE": None, "CODE_PHONE": None, "CODE_URL": None,
    "LOC_STREET": None, "LOC_HOUSENUMBER": None, "LOC_CITY": None,
    "LOC_ZIP": None, "LOC_OTHER": None,
    "LOC_COUNTRY": None,                # conflates nationality/language with country ->
                                        # ethnicity is NOT cleanly testable here (a finding)
    "ORG": None,
    "DATETIME": None,                   # calendar date/time = DIRECT detector's job
    "PRODUCT": None,                    # medication / insurance / device model
    "QUANTITY": None,                   # percentages / money / enumerations
}

# The one borderline class, dual-reported: family/social relations sit adjacent to
# GENERATION/lineage but also cover colleague/boss. Excluded from the headline (approved
# at Checkpoint 1), reported beside it.
DIALOGPII_FLAGGED_CLASSES = frozenset({"PERSON_SOCIAL_RELATION"})

# ---------------------------------------------------------------- chunking (§c)
# One fixed harness rule, applied identically to every document in every corpus.
# 12,000 chars ~= 3,000 est. tokens + ~330 prompt overhead ~= 3,330 < 4,096 (num_ctx).
CHUNK_BUDGET_CHARS = 12_000

# ---------------------------------------------------------------- sampling (§e)
# One draw, fixed seed, sizes fixed before scoring. Approved at Checkpoint 1.
SEED = 42
SAMPLE_SIZES = {
    "tab": 100,        # of 127 (official test split)
    "wiki": 200,       # of 553
    "dialogpii": None, # full English subset, both variants scored as two separate runs
}
