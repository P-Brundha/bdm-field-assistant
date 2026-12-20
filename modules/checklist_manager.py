TYPE_CHECKLIST_OVERRIDES = {
    "Premium Reseller": [
        "Was premium assortment and stock availability reviewed?",
        "Were high-value account payments discussed?",
        "Were upgrades or launches relevant to the outlet discussed?",
        "Were business challenges or owner expectations captured?",
        "Was a next order or executive follow-up agreed?",
    ],
    "Mobile Specialist": [
        "Was handset and accessory stock availability reviewed?",
        "Were fast-moving models and shortages discussed?",
        "Were outstanding payments discussed?",
        "Were local demand challenges identified?",
        "Was the next order or replenishment action agreed?",
    ],
}

DEFAULT_CHECKLIST = [
    "Was billing performance reviewed?",
    "Was stock availability discussed?",
    "Were outstanding payments discussed?",
    "Were business challenges identified?",
    "Was the next order or follow-up agreed?",
]


def checklist_for_outlet_type(outlet_type: str) -> list[str]:
    if outlet_type in TYPE_CHECKLIST_OVERRIDES:
        return TYPE_CHECKLIST_OVERRIDES[outlet_type]
    return DEFAULT_CHECKLIST
