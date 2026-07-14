"""meraki_build — turn a declarative network design into validated artifacts.

The design (``design/organization.yaml`` + ``design/sites/*.yaml``) is the single
source of truth. This package loads it, validates it as a *gate*, allocates
addressing with best-fit VLSM, and renders the artifacts a build consumes:
a subnet plan, a hardware bill of materials, Mermaid topology diagrams, and a
Terraform-ready ``tfvars`` JSON.
"""

__version__ = "0.1.0"

from .loader import load_design
from .models import Design, Organization, Site

__all__ = ["load_design", "Design", "Organization", "Site", "__version__"]
