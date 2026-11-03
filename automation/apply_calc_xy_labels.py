"""Apply LibreOffice-native cell-range labels to the AA cost/intelligence chart.

The workbook is first created with openpyxl.  LibreOffice Calc stores XY
data-label ranges through chart2/UNO, not through the ordinary OOXML series
title.  This small post-processing step therefore requires a running Calc
UNO listener and deliberately writes to a separate output workbook.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path
import tempfile
from typing import Any
import xml.etree.ElementTree as ET
import zipfile

import uno
from com.sun.star.beans import PropertyValue


SHEET_NAME = "AA Intelligence vs OR Kosten"
CHART_NAME = "Chart 1"
LABEL_RANGE = "$'AA Intelligence vs OR Kosten'.$V$6:$V$259"
CURRENCY_FORMAT_CODE = r"[$$-409]#,##0.00;[RED]\-[$$-409]#,##0.00;[$$-409]0.00"
CHART_NS = "http://schemas.openxmlformats.org/drawingml/2006/chart"
DRAWING_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS = {"c": CHART_NS, "a": DRAWING_NS}

ET.register_namespace("c", CHART_NS)
ET.register_namespace("a", DRAWING_NS)


def prop(name: str, value: object) -> PropertyValue:
    item = PropertyValue()
    item.Name = name
    item.Value = value
    return item


def restore_intelligence_x_axis_currency_format(workbook_path: Path) -> None:
    """Restore the visible USD format Calc may reset to General on save.

    This is a narrow OOXML patch after the Calc round-trip. It changes only
    the bottom value axis of the chart titled "AA Intelligence Index vs.
    OpenRouter-Task-Kosten"; all other package members are copied unchanged.
    """
    chart_member: str | None = None
    updated_chart: bytes | None = None
    with zipfile.ZipFile(workbook_path, "r") as source:
        package_members = source.infolist()
        package_data = {info.filename: source.read(info.filename) for info in package_members}
        chart_names = [
            name
            for name in package_data
            if name.startswith("xl/charts/chart") and name.endswith(".xml")
        ]
        for name in chart_names:
            root = ET.fromstring(package_data[name])
            titles = root.findall(".//c:title", NS)
            title_text = " ".join(
                text
                for title in titles
                for node in title.iter()
                if (text := (node.text or "").strip())
            )
            if "AA Intelligence Index vs. OpenRouter-Task-Kosten" not in title_text:
                continue
            bottom_axes = [
                axis
                for axis in root.findall(".//c:valAx", NS)
                if (position := axis.find("c:axPos", NS)) is not None
                and position.get("val") == "b"
            ]
            if len(bottom_axes) != 1:
                raise RuntimeError(
                    f"Expected one bottom X axis in {name}, found {len(bottom_axes)}"
                )
            axis = bottom_axes[0]
            num_format = axis.find("c:numFmt", NS)
            if num_format is None:
                num_format = ET.Element(f"{{{CHART_NS}}}numFmt")
                title = axis.find("c:title", NS)
                insert_at = list(axis).index(title) + 1 if title is not None else len(axis)
                axis.insert(insert_at, num_format)
            num_format.set("formatCode", CURRENCY_FORMAT_CODE)
            num_format.set("sourceLinked", "0")
            chart_member = name
            updated_chart = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            break

    if chart_member is None or updated_chart is None:
        raise RuntimeError(
            "Could not find the AA Intelligence Index task-cost chart to format"
        )

    temp_fd, temp_name = tempfile.mkstemp(
        prefix=f"{workbook_path.stem}.", suffix=".tmp", dir=workbook_path.parent
    )
    os.close(temp_fd)
    try:
        with zipfile.ZipFile(temp_name, "w", zipfile.ZIP_DEFLATED) as target:
            for info in package_members:
                data = (
                    updated_chart
                    if info.filename == chart_member
                    else package_data[info.filename]
                )
                target.writestr(info, data)
        os.replace(temp_name, workbook_path)
    finally:
        if os.path.exists(temp_name):
            os.unlink(temp_name)


def position_cost_charts_side_by_side(sheet: Any) -> None:
    """Place the two native chart shapes side by side outside hidden columns."""
    draw_page = sheet.getDrawPage()
    chart_shapes = [
        draw_page.getByIndex(index)
        for index in range(draw_page.getCount())
        if draw_page.getByIndex(index).getShapeType()
        == "com.sun.star.drawing.OLE2Shape"
    ]
    if len(chart_shapes) != 2:
        raise RuntimeError(
            f"Expected two native chart shapes, found {len(chart_shapes)}"
        )

    intelligence_chart, coding_chart = chart_shapes
    first_position = intelligence_chart.Position
    first_size = intelligence_chart.Size

    target = uno.createUnoStruct("com.sun.star.awt.Point")
    target.X = first_position.X + first_size.Width + 2500
    target.Y = first_position.Y
    coding_chart.setPosition(target)

    second_position = coding_chart.Position
    if second_position.X < first_position.X + first_size.Width:
        raise RuntimeError("The Coding chart still overlaps the Intelligence chart")


def apply_labels(input_path: Path, output_path: Path, port: int) -> None:
    local_context = uno.getComponentContext()
    resolver = local_context.ServiceManager.createInstanceWithContext(
        "com.sun.star.bridge.UnoUrlResolver", local_context
    )
    context = resolver.resolve(
        f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
    )
    desktop = context.ServiceManager.createInstanceWithContext(
        "com.sun.star.frame.Desktop", context
    )
    document = desktop.loadComponentFromURL(
        uno.systemPathToFileUrl(str(input_path.resolve())),
        "_blank",
        0,
        (prop("Hidden", True), prop("ReadOnly", False), prop("UpdateDocMode", 3)),
    )
    if document is None:
        raise RuntimeError(f"LibreOffice could not open {input_path}")
    try:
        sheet = document.getSheets().getByName(SHEET_NAME)
        charts = sheet.getCharts()
        names = charts.getElementNames()
        if not names:
            raise RuntimeError(f"No chart found on sheet {SHEET_NAME!r}")
        chart = charts.getByName(CHART_NAME if CHART_NAME in names else names[0])
        chart_model = chart.getEmbeddedObject()
        coordinate_system = chart_model.getFirstDiagram().getCoordinateSystems()[0]
        chart_type = coordinate_system.getChartTypes()[0]
        series = chart_type.getDataSeries()[0]

        label_field = context.ServiceManager.createInstanceWithContext(
            "com.sun.star.chart2.DataPointCustomLabelField", context
        )
        label_field.setFieldType(
            uno.Enum(
                "com.sun.star.chart2.DataPointCustomLabelFieldType", "CELLRANGE"
            )
        )
        label_field.setDataLabelsRange(True)
        label_field.setCellRange(LABEL_RANGE)
        series.CustomLabelFields = (label_field,)

        label = series.Label
        label.ShowCustomLabel = True
        label.ShowNumber = False
        label.ShowCategoryName = False
        label.ShowSeriesName = False
        label.ShowLegendSymbol = False
        series.Label = label

        document.calculateAll()
        position_cost_charts_side_by_side(sheet)
        document.storeAsURL(
            uno.systemPathToFileUrl(str(output_path.resolve())),
            (prop("FilterName", "Calc MS Excel 2007 XML"), prop("Overwrite", True)),
        )
    finally:
        document.close(True)
    restore_intelligence_x_axis_currency_format(output_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--port", type=int, default=2002)
    args = parser.parse_args()
    apply_labels(args.input, args.output, args.port)


if __name__ == "__main__":
    main()
