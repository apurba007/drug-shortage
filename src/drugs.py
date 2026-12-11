"""How a product becomes a "drug": active ingredient + form group.

Salt names are merged (clindamycin phosphate = clindamycin) and forms are grouped
(injectable, oral solid, oral solid ER, oral liquid, topical, eye/ear, inhaled/nasal).
"""
import re

INJ_ROUTES = (r"INTRAVENOUS|INTRAMUSCULAR|SUBCUTANEOUS|INTRATHECAL|EPIDURAL|INTRAVITREAL|INFILTRATION|"
              r"INTRADERMAL|INTRA-ARTICULAR|INTRACAVERNOUS|INTRALESIONAL|PERINEURAL|INTRACARDIAC|"
              r"INTRAOCULAR|INTRAVESICAL|INTRAPERITONEAL|INTRA-ARTERIAL|INTRACAMERAL|INTRASPINAL|"
              r"INTRAVASCULAR|INTRABURSAL|SOFT TISSUE|INTRASYNOVIAL|INTRAPLEURAL|INTRAOSSEOUS|"
              r"CAUDAL BLOCK|NERVE BLOCK|SUBARACHNOID|INTRAVENTRICULAR")
SOLID = r"TABLET|CAPSULE|PILL|LOZENGE|TROCHE|PELLET|GUM|FILM|STRIP|WAFER"


def form_group(form, route):
    """Form group from the NDC dosage form and route."""
    f, r = str(form).upper(), str(route).upper()
    if "INJECT" in f or re.search(INJ_ROUTES, r):
        return "injectable"
    if "OPHTHALMIC" in r or "OTIC" in r:
        return "eye/ear"
    if "RESPIRATORY" in r or "NASAL" in r or "INHAL" in f or ("AEROSOL" in f and "TOPICAL" not in r):
        return "inhaled/nasal"
    if "ORAL" in r or "SUBLINGUAL" in r or "BUCCAL" in r:
        if re.search(SOLID, f):
            return "oral solid ER" if re.search(r"EXTENDED|DELAYED", f) else "oral solid"
        return "oral liquid"
    if re.search(r"TOPICAL|TRANSDERMAL|CUTANEOUS|PERCUTANEOUS", r):
        return "topical"
    return "other"


def form_from_package(desc):
    """The excluded product file has no dosage form, so read it off the package text."""
    d = str(desc).upper()
    if re.search(r"\bVIAL|AMPUL|SYRINGE|CARTRIDGE|INJECTOR|\bPEN\b|\bBAG\b|CONTAINER, FLEXIBLE", d):
        return "injectable"
    if re.search(r"TABLET|CAPSULE|CAPLET|LOZENGE|TROCHE", d):
        return "oral solid"
    if re.search(r"INHALER|NEBUL|CANISTER", d):
        return "inhaled/nasal"
    if re.search(r"\bTUBE\b|PATCH|\bJAR\b", d):
        return "topical"
    return None


def form_from_name(name):
    """Form from a shortage name such as 'Hydromorphone Hydrochloride Injection'."""
    n = str(name).upper()
    if re.search(r"INJECT|FOR SOLUTION|INFUSION", n):
        return "injectable"
    if re.search(r"OPHTHALMIC|OTIC", n):
        return "eye/ear"
    if re.search(r"TABLET|CAPSULE", n):
        return "oral solid ER" if re.search(r"EXTENDED|DELAYED", n) else "oral solid"
    if re.search(r"ORAL|SYRUP|ELIXIR", n):
        return "oral liquid"
    if re.search(r"SPRAY|INHAL|NEBUL", n):
        return "inhaled/nasal"
    if re.search(r"CREAM|OINTMENT|GEL|PATCH|LOTION", n):
        return "topical"
    return None


# Salts and hydrates that don't change the drug. Long-acting esters (decanoate,
# cypionate) are kept because they are different products.
SALTS = set("""HYDROCHLORIDE DIHYDROCHLORIDE HCL HYDROBROMIDE SODIUM DISODIUM POTASSIUM CALCIUM
MAGNESIUM PHOSPHATE SULFATE ACETATE CITRATE TARTRATE BITARTRATE MALEATE FUMARATE SUCCINATE MESYLATE
DIMESYLATE BESYLATE BROMIDE CHLORIDE MONOHYDRATE DIHYDRATE TRIHYDRATE SESQUIHYDRATE HEMIHYDRATE
HYDRATE ANHYDROUS HYCLATE LACTATE GLUCONATE NITRATE OXALATE PAMOATE SACCHARATE ASPARTATE
TROMETHAMINE MALATE TOSYLATE MONOSODIUM BICARBONATE""".split())

# words to strip from a shortage name to leave the ingredient
FORM_WORDS = (r"\b(INJECTION|INJECTABLE|TABLET|CAPSULE|ORAL|SOLUTION|SUSPENSION|OPHTHALMIC|OTIC|"
              r"OINTMENT|CREAM|SPRAY|POWDER|FOR|CONCENTRATE|EXTENDED|RELEASE|DELAYED|CHEWABLE|KIT|"
              r"IRRIGANT|FILM|\d+(\.\d+)?%)\b.*$")


def base(ingredient):
    w = re.sub(r",\s*UNSPECIFIED FORM|\(.*?\)", "", ingredient.upper()).split()
    if not w or w[0] in SALTS:          # SODIUM CHLORIDE, POTASSIUM CHLORIDE stay whole
        return " ".join(w)
    while len(w) > 1 and w[-1] in SALTS:
        w.pop()
    return " ".join(w)


def norm_ing(s, sep=r"\s*;\s*"):
    """'CLINDAMYCIN PHOSPHATE' -> 'CLINDAMYCIN'; combinations are sorted and joined with ' / '."""
    parts = [base(p) for p in re.split(sep, str(s)) if p.strip()]
    return " / ".join(sorted(set(p for p in parts if p)))


def norm_name(s):
    """Same, for names like 'Tobramycin and Dexamethasone'."""
    return norm_ing(s, sep=r"\s+AND\s+|\s*,\s*|\s*/\s*|\s*;\s*")
