#!/usr/bin/env python3
# © 2026 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)
from odoo import fields, models


class CodeGeneratorView(models.Model):
    _inherit = "code.generator.view"

    # The view writer writes the views whose type is in this selection:
    # base_geoengine adds the geoengine type to ir.ui.view
    view_type = fields.Selection(
        selection_add=[("geoengine", "Geoengine")],
        ondelete={"geoengine": "cascade"},
    )
