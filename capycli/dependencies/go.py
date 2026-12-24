# -------------------------------------------------------------------------------
# Copyright (c) 2026 ritusinhrathod2-svg
# Copyright (c) 2026 Siemens
# All Rights Reserved.
# Author: ritusinhrathod2@gmail.com
# Author: thomas.graf@siemens.com
#
# SPDX-License-Identifier: MIT
# -------------------------------------------------------------------------------

import logging
import os
import re
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import requests
from cyclonedx.contrib.license.factories import LicenseFactory
from cyclonedx.model import ExternalReference, ExternalReferenceType, XsUri
from cyclonedx.model.bom import Bom
from cyclonedx.model.component import Component
from packageurl import PackageURL

import capycli.common.script_base
from capycli import get_logger
from capycli.bom.findsources import FindSources
from capycli.common.capycli_bom_support import SbomCreator, SbomWriter
from capycli.common.print import print_red, print_text, print_yellow
from capycli.dependencies.python import GetPythonDependencies
from capycli.main.result_codes import ResultCode

LOG = get_logger(__name__)


@dataclass
class GoModule:
    """Represents a Go module dependency."""
    name: str
    version: str
    indirect: bool = False


class GetGoDependencies(capycli.common.script_base.ScriptBase):
    """Determine Go components/dependencies for a given project."""

    def __init__(self) -> None:
        self.verbose = False

    def get_package_meta_info(self, name: str, version: str) -> Optional[Dict[str, Any]]:
        """Retrieve metadata for a Go module from deps.dev API."""
        encoded_name = quote(name, safe="")
        url = f"https://api.deps.dev/v3/systems/go/packages/{encoded_name}/versions/{version}"

        if self.verbose:
            LOG.debug("  Retrieving meta data for " + name + ", " + version)

        try:
            response = requests.get(url, timeout=10)
            if not response.ok:
                print_yellow(
                    "  WARNING: no meta data available for package "
                    + name + ", " + version)
                return None

            return response.json()
        except Exception as ex:
            print_red(
                "  ERROR: unable to retrieve meta data for package "
                + name + ", " + version + ": " + str(ex))

        return None

    def add_meta_data_to_bomitem(self, cxcomp: Component) -> None:
        """Look up metadata for the given CycloneDX component."""
        version = cxcomp.version or ""
        metadata = self.get_package_meta_info(cxcomp.name, version)
        if not metadata:
            LOG.debug(f"No metadata found for {cxcomp.name}, {cxcomp.version}")
            return

        vcs = ""
        links = metadata.get("links", [])
        for link in links:
            label = link.get("label", "").upper()
            url = link.get("url", "")
            if not url:
                continue
            if label in ("SOURCE_REPO", "HOMEPAGE"):
                ref_type = (
                    ExternalReferenceType.VCS
                    if label == "SOURCE_REPO"
                    else ExternalReferenceType.WEBSITE
                )
                cxcomp.external_references.add(
                    ExternalReference(type=ref_type, url=XsUri(url))
                )
                vcs = url

        licenses = metadata.get("licenses", [])
        for license_info in licenses:
            license_factory = LicenseFactory()
            cxcomp.licenses.add(license_factory.make_with_name(license_info))
            LOG.debug("  got license")

        # Extra for Go packages from golang.org/x
        if vcs.startswith("https://go.googlesource.com/"):
            # *guess* GitHub repository URL for golang.org/x packages
            vcs = "https://github.com/golang/" + vcs[len("https://go.googlesource.com/"):]

        # if we have a VCS URL *and* it points to a GitHub repository,
        # try to find the source code URL
        source_url = ""
        if vcs and FindSources.is_github_repo(vcs):
            fs = FindSources()

            # first try to guess the source code URL.
            # this works for GitHub releases and does no require
            # rate-limited GitHub API calls
            source_url = fs.guess_source_code_url(vcs, version=version)
            if source_url:
                ext_ref = ExternalReference(
                    type=ExternalReferenceType.SOURCE_DISTRIBUTION,
                    url=XsUri(source_url))
                cxcomp.external_references.add(ext_ref)
                LOG.debug("  got GitHub source file url")
            else:
                # ok, guess does not help.
                # Lets hope that the GitHub API can help us
                # before we run into rate-limiting issues
                source_url = fs.get_github_source_url(vcs, version=version)
                if source_url:
                    ext_ref = ExternalReference(
                        type=ExternalReferenceType.SOURCE_DISTRIBUTION,
                        url=XsUri(source_url))
                    cxcomp.external_references.add(ext_ref)
                    LOG.debug("  got GitHub source file url")

    def _strip_inline_comment(self, line: str) -> Tuple[str, bool]:
        """Strip inline // comments and detect // indirect marker."""
        indirect = False
        if "//" in line:
            parts = line.split("//", 1)
            comment = parts[1].strip().lower()
            if "indirect" in comment:
                indirect = True
            return parts[0].strip(), indirect
        return line.strip(), indirect

    def parse_go_mod(self, filename: str) -> List[GoModule]:
        """Parse a go.mod file and return resolved GoModule dependencies."""
        if not os.path.isfile(filename):
            print_red("go.mod file not found: " + filename)
            sys.exit(ResultCode.RESULT_FILE_NOT_FOUND)

        with open(filename, "r", encoding="utf-8") as fin:
            lines = fin.readlines()

        requires: List[GoModule] = []
        replacements: Dict[Tuple[str, Optional[str]], Tuple[str, str]] = {}
        exclusions: set[Tuple[str, str]] = set()

        in_require_block = False
        in_replace_block = False
        in_exclude_block = False

        for raw_line in lines:
            line, indirect = self._strip_inline_comment(raw_line)
            if not line:
                continue

            if line == ")":
                in_require_block = False
                in_replace_block = False
                in_exclude_block = False
                continue

            if line.startswith("require ("):
                in_require_block = True
                continue
            if line.startswith("replace ("):
                in_replace_block = True
                continue
            if line.startswith("exclude ("):
                in_exclude_block = True
                continue

            if in_require_block or line.startswith("require "):
                entry = line[len("require "):].strip() if line.startswith("require ") else line
                parts = entry.split()
                if len(parts) >= 2:
                    requires.append(GoModule(name=parts[0], version=parts[1], indirect=indirect))
                continue

            if in_replace_block or line.startswith("replace "):
                entry = line[len("replace "):].strip() if line.startswith("replace ") else line
                match = re.match(r"^(\S+)(?:\s+(\S+))?\s*=>\s*(\S+)\s+(\S+)$", entry)
                if match:
                    old_name, old_ver, new_name, new_ver = match.groups()
                    replacements[(old_name, old_ver)] = (new_name, new_ver)
                continue

            if in_exclude_block or line.startswith("exclude "):
                entry = line[len("exclude "):].strip() if line.startswith("exclude ") else line
                parts = entry.split()
                if len(parts) >= 2:
                    exclusions.add((parts[0], parts[1]))
                continue

        resolved: List[GoModule] = []
        seen: set[Tuple[str, str]] = set()
        for mod in requires:
            if (mod.name, mod.version) in exclusions:
                continue

            if (mod.name, mod.version) in replacements:
                new_name, new_ver = replacements[(mod.name, mod.version)]
                mod = GoModule(name=new_name, version=new_ver, indirect=mod.indirect)
            elif (mod.name, None) in replacements:
                new_name, new_ver = replacements[(mod.name, None)]
                mod = GoModule(name=new_name, version=new_ver, indirect=mod.indirect)

            key = (mod.name, mod.version)
            if key not in seen:
                seen.add(key)
                resolved.append(mod)

        return resolved

    def _build_purl(self, name: str, version: str) -> PackageURL:
        """Build a PackageURL for a Go module."""
        if "/" in name:
            namespace, pkg_name = name.rsplit("/", 1)
            return PackageURL(type="golang", namespace=namespace, name=pkg_name, version=version)
        return PackageURL(type="golang", name=name, version=version)

    def sbom_from_go_mod(self, folder: str, search_meta_data: bool) -> Bom:
        """Create a CycloneDX SBOM from go.mod in the given folder."""
        go_mod_path = os.path.join(folder, "go.mod")
        modules = self.parse_go_mod(go_mod_path)

        components: List[Component] = []
        for mod in modules:
            purl = self._build_purl(mod.name, mod.version)
            cxcomp = Component(
                name=mod.name,
                version=mod.version,
                purl=purl,
                bom_ref=purl.to_string(),
            )

            # for Go modules, add a website external reference based on the module name
            ext_ref = ExternalReference(
                type=ExternalReferenceType.WEBSITE,
                url=XsUri(f"https://{mod.name}"))
            cxcomp.external_references.add(ext_ref)

            if search_meta_data:
                self.add_meta_data_to_bomitem(cxcomp)
            components.append(cxcomp)

        return SbomCreator.create(components, addlicense=True, addprofile=True, addtools=True)

    def run(self, args: Any) -> None:
        """Main method()"""
        if args.debug:
            global LOG
            LOG = capycli.get_logger(__name__)
        else:
            logging.getLogger("requests").setLevel(logging.WARNING)
            logging.getLogger("urllib3").setLevel(logging.WARNING)
            logging.getLogger("urllib3.connectionpool").setLevel(logging.WARNING)

        print_text(
            "        \n" + capycli.get_app_signature()
            + " - Determine Go components/dependencies\n")

        if args.help:
            print("usage: capycli getdependencies go [-i INPUTFILE] [-o OUTFILE] [-v] [--search-meta-data]")
            print("")
            print("Determine Go project dependencies")
            print("")
            print("optional arguments:")
            print("    -h, --help                     show this help message and exit")
            print("    -i FOLDER, --inputfile FOLDER  folder with the Go project (containing go.mod)")
            print("    -o OUTFILE, --outfile OUTFILE  output SBOM file")
            print("    -v, --verbose                  verbose output")
            print("    --search-meta-data             search for package meta data")
            return

        if not args.inputfile:
            print_red("No input folder specified!")
            sys.exit(ResultCode.RESULT_COMMAND_ERROR)

        if not os.path.isdir(args.inputfile):
            print_red("Input folder not found!")
            sys.exit(ResultCode.RESULT_FILE_NOT_FOUND)

        if not args.outputfile:
            print_red("No output SBOM file specified!")
            sys.exit(ResultCode.RESULT_COMMAND_ERROR)

        self.verbose = args.verbose

        sbom = self.sbom_from_go_mod(args.inputfile, args.search_meta_data)

        GetPythonDependencies.check_meta_data(sbom, self.verbose)

        if self.verbose:
            print()

        print_text("Writing new SBOM to " + args.outputfile)
        SbomWriter.write_to_json(sbom, args.outputfile, True)
        print_text(" " + self.get_comp_count_text(sbom) + " items written to file.")

        print()
