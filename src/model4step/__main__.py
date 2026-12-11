"""Package python : model4step."""

from pathlib import Path

import model4step._affectation as step4
import model4step._choix_modal as step3
import model4step._distribution as step2
import model4step._generation as step1
import model4step._init_data as init_data
from model4step.utils import *

if __name__ == "__main__":
    print("-" * 90)
    print("MODEL 4 STEP")
    print("-" * 90)

    pop = RAW_DIR / "pop.gpkg"
    za = RAW_DIR / "za.gpkg"
    routes = RAW_DIR / "routes.gpkg"

    need_init_data = False

    if not Path(pop).exists():
        print("Raw population data not found.")
        need_init_data = True

    if not Path(za).exists():
        print("Raw ZA data not found.")
        need_init_data = True

    if not Path(routes).exists():
        print("Raw routes data not found.")
        need_init_data = True

    if need_init_data:
        print("Initialization of raw data is required.")
        proceed = (
            input("Do you want to initialize the raw data now? (y/n): ").strip().lower()
        )
        if proceed != "y":
            print("Raw data initialization aborted. Main execution will exit.")
            exit()
        in_file = input("Please provide the path to the geojson footprint: ")
        in_res = input(
            "Please provide the resolution (200m / 1km) default is 1km: "
        ).strip()
        in_imp = input("Please provide the importance (1-6) default is 4: ").strip()

        init_data.main(
            [
                "--geojson",
                in_file,
                "--resolution",
                in_res if len(in_res) > 0 else "1km",
                "--importance",
                int(in_imp) if len(in_imp) > 0 else 4,
            ]
        )

    deplacements = PROCESSED_DIR / "deplacements.gpkg"

    gdf_step1 = step1.main(pop)

    if not Path(deplacements).exists():
        print("Processed deplacements data not found. Check step 1")
        exit()

    gdf_step2 = step2.main(za, deplacements)

    if not Path(deplacements).exists():
        print("Processed deplacements data not found. Check step 2")
        exit()

    gdf_step3 = step3.main(deplacements)

    if not Path(deplacements).exists():
        print("Processed deplacements data not found. Check step 3")
        exit()

    gdf_step4 = step4.main(deplacements, routes)
