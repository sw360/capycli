# ------------------------------------------------
# Update SBOMs

# SPDX-FileCopyrightText: (c) 2026 Siemens
# SPDX-License-Identifier: MIT
# ------------------------------------------------

# 2026-12-23, T. Graf

# update requirements.txt
poetry export --without-hashes --format=requirements.txt > requirements.txt

# The CycloneDX tool does not (yet) support Poetry V2
# Write-Host "sbom_all.cyclonedx.json ..."
# cyclonedx-py poetry > .\SBOM\sbom.cdx.json
# & "$env:USERPROFILE\.local\bin\cyclonedx-py.exe" poetry > .\SBOM\sbom.cdx.json

Write-Host "sbom_no_dev.cyclonedx.json ..."
poetry run capycli getdependencies python -i .\poetry.lock -o .\SBOM\sbom_no_dev.cyclonedx.json --search-meta-data -v

Write-Host "Done."

# -----------------------------------
# -----------------------------------
