"""Sum the greenhouse-gas emissions in the PlasticsEurope PP Eco-profile (ILCD XML)
and recompute its GWP100 with IPCC AR6 factors, as a check against the report."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd

NS = {"p": "http://lca.jrc.it/ILCD/Process", "c": "http://lca.jrc.it/ILCD/Common"}

# IPCC AR6 GWP100 (kg CO2e per kg); covers >99.9 % of this dataset's GWP
GWP100_AR6 = {
    "Carbon dioxide, fossil": 1.0,
    "Carbon dioxide, from soil or biomass stock": 1.0,
    "Methane, fossil": 29.8,
    "Methane, non-fossil": 27.0,
    "Methane, from soil or biomass stock": 27.0,
    "Dinitrogen monoxide": 273.0,
    "Sulfur hexafluoride": 25200.0,
    "Tetrafluoromethane": 7380.0,
    "Trifluoromethane": 14600.0,
    "Chlorodifluoromethane": 1960.0,
}


def main(path):
    root = ET.parse(path).getroot()
    rows = []
    for ex in root.iter(f"{{{NS['p']}}}exchange"):
        name = ex.find("p:referenceToFlowDataSet/c:shortDescription", NS).text
        amount = float(ex.find("p:meanAmount", NS).text)
        parts = name.split(" - ")
        if len(parts) >= 2 and parts[1] == "emissions to air":
            rows.append({"gas": parts[0], "kg": amount})
    air = pd.DataFrame(rows)
    ghg = air[air.gas.isin(GWP100_AR6)].groupby("gas", as_index=False).kg.sum()
    ghg["gwp100"] = ghg.gas.map(GWP100_AR6)
    ghg["kg_co2e"] = ghg.kg * ghg.gwp100
    ghg = ghg.sort_values("kg_co2e", ascending=False)

    Path("results").mkdir(exist_ok=True)
    ghg.to_csv("results/ecoprofile_pp_ghg.csv", index=False)
    pd.set_option("display.float_format", "{:.4e}".format)
    print(ghg.to_string(index=False))
    print(f"\nGWP100 recomputed: {ghg.kg_co2e.sum():.3f} kg CO2e per kg PP "
          "(report: 1.92, EF 3.1 / IPCC 2021)")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else
         "data/external/PE and PP/1kg  PP product--PP--EUROPE.xml")