"""Treatment catalogue with sample PKR price ranges and bilingual aliases."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Treatment:
    id: str
    name_en: str
    name_ur: str  # Roman Urdu label
    price_min_pkr: int
    price_max_pkr: int
    duration_minutes: int
    aliases: tuple[str, ...] = ()

    def name(self, lang: str = "en") -> str:
        return self.name_ur if lang == "ur" else self.name_en


# Sample/illustrative prices for Lahore private dental practice ranges.
# They are NOT quotes from a real clinic; a dentist confirms the final
# price after examination.
TREATMENTS: tuple[Treatment, ...] = (
    Treatment("checkup", "Checkup & Consultation", "Checkup aur Mashwara",
              1000, 2000, 20, ("checkup", "check up", "consultation",
                               "mashwara", "muaina", "examination")),
    Treatment("cleaning", "Teeth Cleaning (Scaling & Polishing)",
              "Daanton ki Safai (Scaling)",
              3000, 6000, 45, ("cleaning", "scaling", "polishing", "safai",
                               "clean", "teeth clean")),
    Treatment("filling", "Tooth Filling", "Daant ki Bharai (Filling)",
              4000, 8000, 40, ("filling", "bharai", "cavity", "fill")),
    Treatment("root_canal", "Root Canal Treatment", "Root Canal (Nas ka Ilaaj)",
              12000, 25000, 60, ("root canal", "rct", "nas ka ilaaj",
                                 "nerve treatment")),
    Treatment("extraction", "Tooth Extraction", "Daant Nikalwana",
              3000, 8000, 30, ("extraction", "nikalwana", "nikalna",
                               "remove tooth", "tooth removal", "ukharna")),
    Treatment("crown", "Dental Crown (Cap)", "Daant par Cap (Crown)",
              15000, 35000, 45, ("crown", "cap", "zirconia", "pfm")),
    Treatment("whitening", "Teeth Whitening", "Daant Safaid Karwana",
              15000, 30000, 60, ("whitening", "whiten", "safaid", "bleaching")),
    Treatment("braces", "Braces Consultation", "Braces ka Mashwara",
              2000, 3000, 30, ("braces", "aligner", "aligners", "taar",
                               "orthodontic")),
    Treatment("implant", "Dental Implant Consultation", "Implant ka Mashwara",
              2000, 3000, 30, ("implant", "implants")),
    Treatment("kids", "Kids Dentistry", "Bachon ke Daant",
              2000, 5000, 30, ("kids", "child", "bachon", "bacha",
                               "children", "pediatric", "paediatric")),
)

_BY_ID = {t.id: t for t in TREATMENTS}


def get_treatment(treatment_id: str) -> Treatment | None:
    return _BY_ID.get(treatment_id)


def find_treatment(text: str) -> Treatment | None:
    """Return the treatment whose longest alias appears in *text*.

    Longest-alias-wins avoids e.g. "root canal" being shadowed by a
    shorter generic alias of another treatment.
    """
    lowered = text.lower()
    best: Treatment | None = None
    best_len = 0
    for treatment in TREATMENTS:
        for alias in (treatment.name_en.lower(),) + treatment.aliases:
            if (len(alias) > best_len
                    and re.search(rf"\b{re.escape(alias)}\b", lowered)):
                best, best_len = treatment, len(alias)
    return best


def format_price(treatment: Treatment) -> str:
    if treatment.price_min_pkr == treatment.price_max_pkr:
        return f"PKR {treatment.price_min_pkr:,}"
    return f"PKR {treatment.price_min_pkr:,}-{treatment.price_max_pkr:,}"


def catalogue_text(lang: str = "en") -> str:
    header = ("Hamari treatments aur sample prices:" if lang == "ur"
              else "Our treatments and sample price ranges:")
    lines = [header]
    for i, t in enumerate(TREATMENTS, start=1):
        lines.append(
            f"{i}. {t.name(lang)} - {format_price(t)} "
            f"(~{t.duration_minutes} min)")
    note = ("Final price muainay ke baad dentist confirm karte hain."
            if lang == "ur" else
            "The dentist confirms the final price after examination.")
    lines.append(note)
    return "\n".join(lines)
