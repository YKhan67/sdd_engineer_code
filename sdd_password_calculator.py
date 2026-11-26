"""
sdd_password_calculator.py
==========================
Direct port of scripts/sddPasswordCalculator.js

Public API:
    BRANDS                       -> {"JAG": {...}, "LR": {...}}
    create_sdd_engineer_code     -> fn(seed, vin, brand, access_option) -> dict
    calculate_password           -> fn(vin, seed, brand, option) -> str  (thin wrapper)
"""

import re

# ---------------------------------------------------------------------------
# Cipher tables (verbatim from sddPasswordCalculator.js)
# ---------------------------------------------------------------------------
BASE_CIPHER_KEY        = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SEED_CIPHER_VALUES     = "G7HM8CPLFAQW2R9Y1DE3SVU4O5KTJB6XNIZ0"
PASSWORD_CIPHER_VALUES = "CPLFAQW2R9Y1DB3SVU4E5K8JO6XNGZTH7IM0"

# ---------------------------------------------------------------------------
# Access options (verbatim from sddPasswordCalculator.js)
# ---------------------------------------------------------------------------
JAGUAR_OPTIONS = {
    "CA": "X150_ODO_APP",
    "CL": "VIN_BLOCK_EDITOR",
    "CP": "VIN_BYPASS",
    "CR": "CCF_EDITOR",
    "AC": "X351_ODO_APP",
    "LC": "SOFTWARE_DOWNLOAD",
    "PC": "X250_ODO_APP",
    "RC": "X351_RECOVER_KEYS",
}

LANDROVER_OPTIONS = {
    "CA": "TAIWAN_VEHICLE_UPDATE",
    "CL": "L316_ODO_APP",
    "CP": "CCF_EDITOR",
    "CR": "SOFTWARE_DOWNLOAD",
    "AC": "L322_ERASE_KEYS",
    "LC": "L322_RECOVER_KEYS",
    "PC": "L322_ODO_APP",
    "RC": "OPTION_8",
}

BRANDS = {
    "JAG": {"label": "Jaguar",     "options": JAGUAR_OPTIONS},
    "LR":  {"label": "Land Rover", "options": LANDROVER_OPTIONS},
}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _detect_brand(vin: str):
    prefix = vin[:3]
    if prefix == "SAJ":
        return "JAG"
    if prefix == "SAL":
        return "LR"
    return False


def _remap_access_option(access_option: str, from_brand: str, to_brand: str) -> str:
    from_opts = JAGUAR_OPTIONS if from_brand == "JAG" else LANDROVER_OPTIONS
    to_opts   = JAGUAR_OPTIONS if to_brand   == "JAG" else LANDROVER_OPTIONS

    name = from_opts.get(access_option)
    if name:
        for key, value in to_opts.items():
            if value == name:
                return key
    return "CR" if to_brand == "JAG" else "CP"


def _map_strings_to_key_values(keys: str, values: str) -> dict:
    if len(keys) != len(values):
        return {
            "error": (f"Error: Cipher key and value lengths do not match. "
                      f"Keys: {len(keys)}, Values: {len(values)}"),
            "cipherMap": False,
        }
    return {"error": False, "cipherMap": dict(zip(keys, values))}


def _is_valid_24h_time(value: str) -> bool:
    if not re.fullmatch(r"\d{4}", value or ""):
        return False
    hours   = int(value[:2])
    minutes = int(value[2:])
    return 0 <= hours <= 23 and 0 <= minutes <= 59


def _is_valid_access_option(access_option: str, brand: str) -> bool:
    opts = JAGUAR_OPTIONS if brand == "JAG" else LANDROVER_OPTIONS
    return access_option in opts


# ---------------------------------------------------------------------------
# Core routines (each mirrors a JS function of the same name)
# ---------------------------------------------------------------------------
def _check_input(seed: str, vin: str, brand: str) -> dict:
    if len(seed) == 10 and len(vin) == 17:
        detected = _detect_brand(vin)
        return {"error": False, "brand": detected if detected else brand}
    if len(seed) == 10 and len(vin) == 6:
        return {"error": False, "brand": brand}
    if not seed or not vin:
        return {"error": "Error: Please enter both seed and VIN.", "brand": False}
    if len(vin) not in (17, 6):
        return {"error": "Error: VIN must be the full the 17 characters or last 6 characters.",
                "brand": False}
    if len(seed) != 10:
        return {"error": "Error: Seed must be 10 characters long.", "brand": False}
    return {"error": "Error: Unknown error condition occurred and I panicked",
            "brand": False}


def _check_seed_format(seed: str, seed_cipher_map: dict, vin: str) -> dict:
    if len(seed) != 10:
        return {"error": "Seed error: Seed must be 10 characters long.",
                "seedStatus": False}
    if len(vin) != 6:
        return {"error": "Seed error: VIN must be 6 characters long.",
                "seedStatus": False}

    try:
        mapped = [seed_cipher_map[c] for c in seed]
    except KeyError:
        return {"error": "Seed error: Seed contains invalid characters.",
                "seedStatus": False}

    reversed_vin  = ["0"] * 6
    reversed_time = ["0"] * 4

    reversed_vin[0]  = mapped[0]
    reversed_time[0] = mapped[1]
    reversed_vin[2]  = mapped[2]
    reversed_time[1] = mapped[3]
    reversed_vin[3]  = mapped[4]
    reversed_time[2] = mapped[5]
    reversed_vin[4]  = mapped[6]
    reversed_time[3] = mapped[7]
    reversed_vin[5]  = mapped[8]
    reversed_vin[1]  = mapped[9]

    vin_str  = "".join(reversed_vin)
    time_str = "".join(reversed_time)

    if vin_str != vin:
        return {"error": ("Error: Seed does not match the provided VIN. "
                          f"Seed is for VIN ending in: {vin_str}"),
                "seedStatus": False}
    if not _is_valid_24h_time(time_str):
        return {"error": f"Error: Seed contains invalid time value: {time_str}",
                "seedStatus": False}

    return {"error": False, "seedStatus": True,
            "seedTime": time_str, "seedVin": vin_str}


def _generate_password(seed: str, password_cipher_map: dict,
                       brand: str, access_option: str) -> dict:
    if not _is_valid_access_option(access_option, brand):
        return {"error": f"Invalid access option: {access_option} for brand: {brand}",
                "password": False}

    password = ["0"] * 10
    password[0] = password_cipher_map[seed[5]]
    password[1] = password_cipher_map[seed[3]]
    password[2] = password_cipher_map[seed[0]]
    password[3] = password_cipher_map[seed[6]]
    password[4] = password_cipher_map[seed[9]]
    password[5] = password_cipher_map[seed[1]]
    password[6] = password_cipher_map[seed[7]]
    password[7] = password_cipher_map[seed[8]]
    password[8] = password_cipher_map[seed[2]]
    password[9] = password_cipher_map[seed[4]]

    code = "".join(password)
    padding = "CC"
    if brand == "JAG":
        code += access_option + padding
    elif brand == "LR":
        code += padding + access_option

    return {"error": False, "password": code}


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------
def create_sdd_engineer_code(seed: str, vin: str,
                             brand: str, access_option: str) -> dict:
    """Full equivalent of createSddEngineerCode() in the JS."""
    seed = (seed or "").upper().strip()
    vin  = re.sub(r"[\s\-]", "", (vin or "").upper().strip())

    check = _check_input(seed, vin, brand)
    if check["error"]:
        return {"error": check["error"], "password": False,
                "brand": brand, "accessOption": access_option}

    requested_brand = brand
    brand = check["brand"]
    if brand != requested_brand:
        access_option = _remap_access_option(access_option,
                                             requested_brand, brand)

    seed_map = _map_strings_to_key_values(SEED_CIPHER_VALUES, BASE_CIPHER_KEY)
    if seed_map["error"]:
        return {"error": seed_map["error"], "password": False,
                "brand": brand, "accessOption": access_option}

    pw_map = _map_strings_to_key_values(SEED_CIPHER_VALUES, PASSWORD_CIPHER_VALUES)
    if pw_map["error"]:
        return {"error": pw_map["error"], "password": False,
                "brand": brand, "accessOption": access_option}

    seed_check = _check_seed_format(seed, seed_map["cipherMap"], vin[-6:])
    if seed_check["error"]:
        return {"error": seed_check["error"], "password": False,
                "brand": brand, "accessOption": access_option}

    pw = _generate_password(seed, pw_map["cipherMap"], brand, access_option)
    if pw["error"]:
        return {"error": pw["error"], "password": False,
                "brand": brand, "accessOption": access_option}

    return {
        "error":        False,
        "password":     pw["password"],
        "brand":        brand,
        "accessOption": access_option,
        "seedTime":     seed_check["seedTime"],
        "seedVin":      seed_check["seedVin"],
    }


def calculate_password(vin: str, seed: str, brand: str, option: str) -> str:
    """Thin wrapper for callers that only want the string (raises on error)."""
    result = create_sdd_engineer_code(seed, vin, brand, option)
    if result["error"]:
        raise ValueError(result["error"])
    return result["password"]


# ---------------------------------------------------------------------------
# Self-test  (python sdd_password_calculator.py)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    demo = create_sdd_engineer_code("G7HM8CPLFA", "092468", "JAG", "CR")
    print(demo)
    assert demo["error"] is False, demo["error"]
    assert demo["seedVin"] == "092468", demo["seedVin"]
    assert demo["seedTime"] == "1357", demo["seedTime"]
    assert demo["password"] == "QFCW9P2RLACRCC", demo["password"]

    demo_lr = create_sdd_engineer_code("G7HM8CPLFA", "092468", "LR", "CP")
    assert demo_lr["password"] == "QFCW9P2RLACCCP", demo_lr["password"]

    # Brand auto-detect: SAJ... => JAG even if user picked LR
    full_vin = "SAJAA11B1C1D12345"
    auto = create_sdd_engineer_code("G7HM8CPLFA", full_vin, "LR", "CP")
    assert auto["brand"] == "JAG", auto["brand"]
    print("All self-tests passed.")