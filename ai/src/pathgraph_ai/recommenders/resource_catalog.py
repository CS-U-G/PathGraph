"""Packaged resource links and promoted official candidate rows."""
from collections import defaultdict

from pathgraph_ai.recommenders.resource_csv import load_resources
from pathgraph_ai.settings import PACKAGE_DIR, settings

_ESCO_SKILL = "http://data.europa.eu/esco/skill/"

RESOURCES = {
    _ESCO_SKILL + "7ee4c2ea-b349-4bd2-81a3-ec31475d4833": (
        "Applied Statistics", "https://online.stat.psu.edu/stat500/", "Penn State",
    ),
    _ESCO_SKILL + "68ef0e4d-5542-4e64-84f4-752cce5a3c22": (
        "Regression Methods", "https://online.stat.psu.edu/stat501/", "Penn State",
    ),
    _ESCO_SKILL + "6195c5f7-a4fb-425d-a3dd-c4467c4471a3": (
        "Deploy Azure Infrastructure with ARM Templates",
        "https://learn.microsoft.com/en-us/training/modules/create-azure-resource-manager-template-vs-code/",
        "Microsoft Learn",
    ),
    _ESCO_SKILL + "0af062de-eb43-41e9-9b96-249e2cd22d26": (
        "Structuring content with HTML",
        "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content",
        "MDN",
    ),
    _ESCO_SKILL + "c2999f0c-eb37-4cdf-b9b0-82107b628794": (
        "CSS Styling Basics",
        "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics",
        "MDN",
    ),
    _ESCO_SKILL + "ccd0a1d9-afda-43d9-b901-96344886e14d": (
        "The Python Tutorial", "https://docs.python.org/3/tutorial/", "Python Software Foundation",
    ),
    _ESCO_SKILL + "3cd569a2-4f88-4c1e-9995-8dce8c5e51a7": (
        "JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide", "MDN",
    ),
    _ESCO_SKILL + "e5d1f825-60ed-4bdd-872a-e748c387f777": (
        "CSS Styling Basics",
        "https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics",
        "MDN",
    ),
    _ESCO_SKILL + "598de5b0-5b58-4ea7-8058-a4bc4d18c742": (
        "The SQL Language", "https://www.postgresql.org/docs/17/tutorial-sql.html", "PostgreSQL",
    ),
    _ESCO_SKILL + "4c016b68-4116-468c-9dc6-42710c239e4a": (
        "Introduction to C#",
        "https://learn.microsoft.com/en-us/dotnet/csharp/tour-of-csharp/tutorials/",
        "Microsoft Learn",
    ),
    _ESCO_SKILL + "2522a6ce-3202-4ac8-9f5b-b9cb5a3a83a1": (
        "Debug code with Visual Studio Code", "https://code.visualstudio.com/docs/debugtest/debugging", "Microsoft",
    ),
    _ESCO_SKILL + "85f46538-ae70-498a-bfbc-b8ddafe96c7d": (
        "Foundation Level Syllabus, section 2.2.1",
        "https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf#page=29",
        "ISTQB",
    ),
    _ESCO_SKILL + "7961413f-61d0-4722-9cd9-20a050a29899": (
        "First unit tests in Python", "https://docs.python.org/3/library/unittest.html#basic-example",
        "Python Software Foundation",
    ),
    _ESCO_SKILL + "000f1d3d-220f-4789-9c0a-cc742521fb02": (
        "Get started with Haskell", "https://www.haskell.org/get-started/", "Haskell.org",
    ),
    _ESCO_SKILL + "034c29fa-c3ba-45ea-b8f3-bf8e3705e386": (
        "Sequential programming in Erlang", "https://www.erlang.org/doc/system/seq_prog.html", "Erlang/OTP",
    ),
    _ESCO_SKILL + "f47a1998-0beb-43be-9f46-380aa4d183da": (
        "Getting started with Jenkins Pipeline", "https://www.jenkins.io/doc/book/pipeline/getting-started/", "Jenkins",
    ),
    _ESCO_SKILL + "bd14968e-e409-45af-b362-3495ed7b10e0": (
        "Describe cloud computing", "https://learn.microsoft.com/en-us/training/modules/describe-cloud-compute/",
        "Microsoft Learn",
    ),
    _ESCO_SKILL + "f0de4973-0a70-4644-8fd4-3a97080476f4": (
        "What is DevOps?", "https://learn.microsoft.com/en-us/devops/what-is-devops", "Microsoft Learn",
    ),
    _ESCO_SKILL + "08b04e53-ed25-41a2-9f90-0b9cd939ba3d": (
        "Organising research data", "https://sheffield.ac.uk/library/research-data-management/organising-data",
        "University of Sheffield Library",
    ),
    _ESCO_SKILL + "0760bfac-9a03-427a-ad84-ccd33a2f2ae8": (
        "Guidelines for Assessment and Instruction in Mathematical Modeling Education",
        "https://www.siam.org/publications/reports/guidelines-for-assessment-and-instruction-in-mathematical-modeling-education/",
        "SIAM and COMAP",
    ),
    _ESCO_SKILL + "3a2d5b45-56e4-4f5a-a55a-4a4a65afdc43": (
        "Getting Started with scikit-learn",
        "https://scikit-learn.org/stable/getting_started.html",
        "scikit-learn",
    ),
    _ESCO_SKILL + "1c2978b8-bb0d-4249-9c23-877571a4dffa": (
        "AWS Shared Responsibility Model",
        "https://aws.amazon.com/compliance/shared-responsibility-model/",
        "Amazon Web Services",
    ),
    _ESCO_SKILL + "8efa6a7a-6556-4cb8-908d-59d3b5c58d2f": (
        "Cloud Monitoring overview",
        "https://docs.cloud.google.com/monitoring/docs/monitoring-overview",
        "Google Cloud",
    ),
    _ESCO_SKILL + "3ff589b7-68df-4ea5-ae41-b395bdb2378f": (
        "ISO/IEC 27000 overview",
        "https://www.iso.org/standard/27000",
        "ISO",
    ),
}

# These existing beginner resources cover the named overlay concepts directly.
RESOURCES.update({
    "pg:skill/cloud-computing": RESOURCES[_ESCO_SKILL + "bd14968e-e409-45af-b362-3495ed7b10e0"],
    "pg:skill/html": RESOURCES[_ESCO_SKILL + "0af062de-eb43-41e9-9b96-249e2cd22d26"],
    "pg:skill/relational-databases": RESOURCES[_ESCO_SKILL + "598de5b0-5b58-4ea7-8058-a4bc4d18c742"],
    "pg:skill/sql-joins": RESOURCES[_ESCO_SKILL + "598de5b0-5b58-4ea7-8058-a4bc4d18c742"],
    "pg:skill/sql-aggregations": RESOURCES[_ESCO_SKILL + "598de5b0-5b58-4ea7-8058-a4bc4d18c742"],
    "pg:skill/variables": RESOURCES[_ESCO_SKILL + "ccd0a1d9-afda-43d9-b901-96344886e14d"],
    "pg:skill/functions": RESOURCES[_ESCO_SKILL + "ccd0a1d9-afda-43d9-b901-96344886e14d"],
    "pg:skill/control-flow": RESOURCES[_ESCO_SKILL + "ccd0a1d9-afda-43d9-b901-96344886e14d"],
})


VERIFIED_RESOURCES = defaultdict(list)
for catalog in (settings.resources_dir / "catalog.csv", PACKAGE_DIR / "data" / "mobile_resources.csv",
                PACKAGE_DIR / "data" / "computing_resources.csv"):
    if catalog.is_file():
        for row in load_resources(catalog, "verified"):
            entries = VERIFIED_RESOURCES[row["skill_id"]]
            if not any(entry[1] == row["url"] for entry in entries):
                entries.append((row["title"], row["url"], row["provider"]))
for uri, entries in VERIFIED_RESOURCES.items():
    RESOURCES.setdefault(uri, entries[0])


def resources_for(uri, *, verified_only=False):
    if verified_only:
        return list(VERIFIED_RESOURCES.get(uri, ()))
    legacy = [RESOURCES[uri]] if uri in RESOURCES else []
    return list({entry[1]: entry for entry in legacy + VERIFIED_RESOURCES.get(uri, [])}.values())
