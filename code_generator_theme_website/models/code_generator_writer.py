#!/usr/bin/env python3
# © 2021-2025 TechnoLibre (http://www.technolibre.ca)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)
import os
import shutil
import tempfile
import uuid
from collections import defaultdict

from code_writer import CodeWriter
from lxml import etree as ET
from lxml.builder import E

from odoo import api, fields, models
from odoo.models import MAGIC_COLUMNS

from odoo.addons.code_generator import code_generator_data

BREAK_LINE = ["\n"]
BREAK_LINE_OFF = "\n"
XML_VERSION_HEADER = '<?xml version="1.0" encoding="utf-8"?>' + BREAK_LINE_OFF
FROM_ODOO_IMPORTS = ["from odoo import _, api, models, fields"]
MODEL_HEAD = FROM_ODOO_IMPORTS + BREAK_LINE


class CodeGeneratorWriter(models.Model):
    _inherit = "code.generator.writer"

    def set_xml_data_file(self, module):
        super(CodeGeneratorWriter, self).set_xml_data_file(module)
        if not module.theme_website:
            return

        cg_data = code_generator_data.get_code_generator_data(self.env)

        dct_associate_data = {}
        #
        # Actions act_url
        #
        lst_record_xml = []
        for action_act_url in module.o2m_model_act_url:
            lst_field = [
                E.field({"name": "name"}, action_act_url.name),
                E.field({"name": "url"}, action_act_url.url),
                E.field({"name": "target"}, action_act_url.target),
            ]
            id_action = self._get_action_act_url_name(action_act_url)
            dct_associate_data[action_act_url.name] = id_action
            record_xml = E.record(
                {"model": "ir.actions.act_url", "id": id_action}, *lst_field
            )
            lst_record_xml.append(record_xml)

        for action_todo in module.o2m_model_act_todo:
            lst_field = [
                E.field(
                    {
                        "name": "action_id",
                        "ref": dct_associate_data.get(action_todo.action_id.name),
                    }
                ),
                E.field({"name": "state"}, action_todo.state),
            ]
            # TODO force id, cannot support more than 1 action_todo
            record_xml = E.record(
                {"model": "ir.actions.todo", "id": "base.open_menu"},
                *lst_field,
            )
            lst_record_xml.append(record_xml)

        module_file = E.odoo({}, *lst_record_xml)
        data_file_path = os.path.join(cg_data.data_path, f"{module.name}_data.xml")
        result = XML_VERSION_HEADER.encode("utf-8") + ET.tostring(
            module_file, pretty_print=True
        )
        cg_data.write_file_binary(data_file_path, result, data_file=True)

    def set_xml_views_file(self, module):
        super(CodeGeneratorWriter, self).set_xml_views_file(module)
        if not module.theme_website:
            return

        cg_data = code_generator_data.get_code_generator_data(self.env)

        # The theme's stylesheets join the asset bundles from the manifest:
        # its palette among the primary variables, after the website's own,
        # and its styles in the frontend bundle
        cg_data.add_manifest_asset(
            "web._assets_primary_variables",
            f"{module.name}/static/src/scss/primary_variables.scss",
        )
        for file_name in ("_variables.scss", "custom.scss"):
            cg_data.add_manifest_asset(
                "web.assets_frontend",
                f"{module.name}/static/src/scss/{file_name}",
            )

    def set_module_python_file(self, module):
        super(CodeGeneratorWriter, self).set_module_python_file(module)
        if not module.theme_website:
            return

        cg_data = code_generator_data.get_code_generator_data(self.env)

        cw = CodeWriter()
        for line in MODEL_HEAD:
            str_line = line.strip()
            cw.emit(str_line)

        cw.emit()
        cw.emit(f"class {self._get_class_name(module.name)}(models.AbstractModel):")
        with cw.indent():
            cw.emit("_inherit = 'theme.utils'")
        cw.emit()
        with cw.indent():
            cw.emit(f"def _{module.name}_post_copy(self, mod):")
            with cw.indent():
                cw.emit("self.disable_view('website_theme_install.customize_modal')")

        file_path = os.path.join(cg_data.models_path, f"{module.name}.py")

        cg_data.write_file_str(file_path, cw.render())

    def set_module_css_file(self, module):
        super(CodeGeneratorWriter, self).set_module_css_file(module)
        if not module.theme_website:
            return

        cg_data = code_generator_data.get_code_generator_data(self.env)

        # _variables.scss files
        cw = CodeWriter(default_width=80)
        # cw.emit(f"$primary: {module.theme_website_primary_color} !default;")
        # cw.emit(f"$secondary: {module.theme_website_secondary_color} !default;")
        # cw.emit(f"$body-color: {module.theme_website_body_color} !default;")
        file_path = os.path.join(cg_data.css_path, "_variables.scss")
        cg_data.write_file_str(file_path, cw.render())

        # custom.scss files
        cw = CodeWriter()
        file_path = os.path.join(cg_data.css_path, "custom.scss")
        cg_data.write_file_str(file_path, cw.render())

        # primary_variables.scss files
        # A palette is a map of named colors o-color-1 to o-color-5 that
        # extends $o-color-palettes; the website values preset selects it,
        # and $o-selected-color-palettes-names lists it in the editor
        palette_name = f"{module.name}-1"
        cw = CodeWriter()
        file_path = os.path.join(cg_data.css_path, "primary_variables.scss")
        cw.emit("//" + "-" * 78)
        cw.emit("// Presets")
        cw.emit("//" + "-" * 78)
        cw.emit()
        cw.emit("$o-website-values-palettes: (")
        with cw.indent():
            cw.emit("(")
            with cw.indent():
                cw.emit(f"'color-palettes-name': '{palette_name}',")
            cw.emit("),")
        cw.emit(");")
        cw.emit()
        cw.emit("//" + "-" * 78)
        cw.emit("// Colors")
        cw.emit("//" + "-" * 78)
        cw.emit()
        cw.emit("$o-color-palettes: map-merge($o-color-palettes, (")
        with cw.indent():
            cw.emit(f"'{palette_name}': (")
            with cw.indent():
                cw.emit(f"'o-color-1': {module.theme_website_primary_color},")
                cw.emit(f"'o-color-2': {module.theme_website_secondary_color},")
                cw.emit(f"'o-color-3': {module.theme_website_extra_1_color},")
                cw.emit(f"'o-color-4': {module.theme_website_body_color},")
                cw.emit(f"'o-color-5': {module.theme_website_text_color},")
            cw.emit("),")
        cw.emit("));")
        cw.emit()
        cw.emit(
            "$o-selected-color-palettes-names:"
            f" append($o-selected-color-palettes-names, '{palette_name}');"
        )
        cg_data.write_file_str(file_path, cw.render())
