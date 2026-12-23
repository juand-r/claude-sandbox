import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from names import base_name, clusters, fort_word, is_ambiguous, map_status, plain, says_gone


def test_plain_strips_accents_and_punctuation():
    assert plain("Lios na gCaorach (Thoir)") == "lios na gcaorach thoir"
    assert plain("Ráth Mór") == "rath mor"


def test_irish_form_decides():
    assert fort_word("Ráth Mór", "RATHMORE") == "rath"
    assert fort_word("An Ráithín", "RAHEEN") == "rath"
    assert fort_word("Cnoc an Leasa", "KNOCKALASSA") == "lios"
    assert fort_word("Dún Garbháin", "DUNGARVAN") == "dun"
    # an English spelling that looks like a fort does not override the Irish
    assert fort_word("Ré Chúil", "RATHCOOL") == ""
    assert is_ambiguous("Ré Chúil", "RATHCOOL")


def test_inflected_forms_count():
    assert fort_word("An Chathair Bhán", "CAHERBAUN") == "cathair"
    assert fort_word("Baile an Chaisil", "CASHELTOWN") == "caiseal"
    assert fort_word("Diméin Dhún Mór", "DUNMORE DEMESNE") == "dun"
    assert fort_word("Na Lisíní", "LISHEENS") == "lios"


def test_ambiguous_names_leave_both_groups():
    assert is_ambiguous("An Dúnán", "DOONANE")
    assert is_ambiguous("Ceatharnach", "CAHERNAGH")
    assert is_ambiguous("", "MOAT FARM")
    assert not is_ambiguous("Ráth Mór", "RATHMORE")
    assert not is_ambiguous("Baile Sheáin", "JOHNSTOWN")
    assert not is_ambiguous("", "COMFORT HILL")


def test_castle_is_not_a_fort():
    assert fort_word("An Caisleán Nua", "NEWCASTLE") == ""
    assert fort_word("Caiseal", "CASHEL") == "caiseal"


def test_english_fallback_only_without_irish():
    assert fort_word("", "LISDUFF") == "lios"
    assert fort_word("", "CAHERMORE") == "cathair"
    assert fort_word("", "DOONBEG") == "dun"
    assert fort_word("", "DUNGANSTOWN") == ""
    assert fort_word("", "BALLYRATH") == ""
    assert fort_word(None, None) == ""


def test_base_name():
    assert base_name("LISMORE UPPER") == "LISMORE"
    assert base_name("RATH (EAST)") == "RATH"
    assert base_name("CLOONE LOWER 2ND PART") == "CLOONE"
    assert base_name("RATHMORE") == "RATHMORE"


def test_map_status():
    assert map_status("Not indicated", "Not indicated") == "off"
    assert map_status("Not indicated", "Hachured (1922)") == "on"
    assert map_status(None, "Not indicated") == "unknown"
    assert map_status("Null", "") == "unknown"
    assert map_status("Fort", None) == "on"


def test_clusters_need_touch_and_same_base():
    c = clusters(["A", "A", "B", "A"], [(0, 1), (1, 2)])
    assert c[0] == c[1] and c[0] != c[2] and c[3] != c[0]


def test_notes_that_say_a_fort_is_gone():
    assert says_gone("In tillage, atop ridge. Levelled; circular enclosure visible as cropmark")
    assert says_gone("Situated in pasture, it is not visible at ground level.")
    assert says_gone("No visible surface trace survives.")
    assert not says_gone("Raised circular area (diam. 36m) defined by a bank and external fosse.")
    assert not says_gone("On level ground, with good views.") and not says_gone(None)
