import pandas as pd


def territory_assignment_disclaimer() -> str:
    return ("The outlet master has no BDM assignment field. "
            "Territory labels come from BDM master and must not be interpreted as outlet assignments.")


def reliable_assigned_outlets() -> set:
    # Assignment cannot be derived safely from the supplied datasets.
    return set()


def territory_distribution(outlets: pd.DataFrame) -> pd.DataFrame:
    if "Town_clean" not in outlets:
        return pd.DataFrame(columns=["Territory", "Outlets"])
    return outlets["Town_clean"].value_counts().rename_axis("Territory").reset_index(name="Outlets")
