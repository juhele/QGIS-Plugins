# -*- coding: utf-8 -*-
from qgis.PyQt.QtGui import QColor
from qgis.core import (
    QgsMarkerSymbol,
    QgsRuleBasedRenderer,
    QgsGraduatedSymbolRenderer,
    QgsRendererRange
)

def make_triangle(color: QColor, size: float = 3.5, stroke_width: float = 0.25) -> QgsMarkerSymbol:
    """Creates a unified triangular symbol for all stations."""
    # color.name() vrátí standardní hex "#rrggbb", funguje v PyQt5 i PyQt6
    # Případně f"{color.red()},{color.green()},{color.blue()},{color.alpha()}"
    return QgsMarkerSymbol.createSimple({
        "name": "triangle",
        "color": f"{color.red()},{color.green()},{color.blue()},{color.alpha()}",
        "outline_color": "0,0,0,255",
        "outline_width": str(stroke_width),
        "size": str(size),
        "size_unit": "MM",
        "scale_method": "area",
    })

def apply_czechrad_style(layer, value_field: str = "doserate_uSvh"):
    """CzechRad detailed 10-class scale (Triangles, µSv/h) + No data."""
    root = QgsRuleBasedRenderer.Rule(None)

    # 1. class No data (gray  #808080) for  NULL values
    no_data_rule = QgsRuleBasedRenderer.Rule(
        make_triangle(QColor("#808080")),
        filterExp=f'"{value_field}" IS NULL',
        label="No data"
    )
    root.appendChild(no_data_rule)

    # 2. Standardní CzechRad intervals
    rules = [
        (0.000, 0.080, QColor(0, 0, 127),   "< 0.08"),
        (0.080, 0.100, QColor(0, 85, 191),  "0.08 - 0.10"),
        (0.100, 0.150, QColor(0, 170, 255), "0.10 - 0.15"),
        (0.150, 0.200, QColor(42, 212, 191),"0.15 - 0.20"),
        (0.200, 0.250, QColor(85, 255, 127),"0.20 - 0.25"),
        (0.250, 0.300, QColor(170, 212, 63),"0.25 - 0.30"),
        (0.300, 0.500, QColor(255, 170, 0), "0.30 - 0.50"),
        (0.500, 1.000, QColor(212, 85, 0),  "0.50 - 1.00"),
        (1.000, 10.00, QColor(170, 0, 0),   "1.00 - 10.00"),
    ]
    for lower, upper, color, label in rules:
        filt = f'"{value_field}" > {lower} AND "{value_field}" <= {upper}' if lower > 0 else \
               f'"{value_field}" >= {lower} AND "{value_field}" <= {upper}'
        root.appendChild(QgsRuleBasedRenderer.Rule(make_triangle(color), filterExp=filt, label=label))

    # 3. ELSE (> 10)
    root.appendChild(QgsRuleBasedRenderer.Rule(make_triangle(QColor(96, 0, 1)), filterExp="ELSE", label="> 10"))

    layer.setRenderer(QgsRuleBasedRenderer(root))
    layer.triggerRepaint()

def apply_svz3_style(layer, value_field: str = "doserate_uSvh"):
    """Czech SVZ 3-class service scale (Triangles)."""
    ranges = [
        QgsRendererRange(0.0, 0.3, make_triangle(QColor(0, 255, 0)), "< 0.3"),
        QgsRendererRange(0.3, 0.5, make_triangle(QColor(255, 255, 0)), "0.3 - 0.5"),
        QgsRendererRange(0.5, 1e8, make_triangle(QColor(170, 0, 0)), "> 0.5"),
    ]
    renderer = QgsGraduatedSymbolRenderer(value_field, ranges)
    renderer.setMode(QgsGraduatedSymbolRenderer.Custom)
    layer.setRenderer(renderer)
    layer.triggerRepaint()

def apply_paa_style(layer, value_field: str = "doserate_uSvh"):
    """PAA default scale (Triangles)."""
    ranges = [
        QgsRendererRange(0.0, 0.1, make_triangle(QColor(29, 173, 174)), "0.0 - 0.1"),
        QgsRendererRange(0.1, 0.2, make_triangle(QColor(29, 138, 174)), "0.1 - 0.2"),
        QgsRendererRange(0.2, 0.3, make_triangle(QColor(29, 101, 174)), "0.2 - 0.3"),
        QgsRendererRange(0.3, 0.5, make_triangle(QColor(26, 22, 124)),  "0.3 - 0.5"),
        QgsRendererRange(0.5, 2.0, make_triangle(QColor(100, 30, 174)), "0.5 - 2.0"),
        QgsRendererRange(2.0, 1e8, make_triangle(QColor(65, 29, 175)),  "> 2.0"),
    ]
    renderer = QgsGraduatedSymbolRenderer(value_field, ranges)
    renderer.setMode(QgsGraduatedSymbolRenderer.Custom)
    layer.setRenderer(renderer)
    layer.triggerRepaint()

def apply_saveecobot_style(layer, value_field: str = "doserate_uSvh"):
    """SaveEcoBot default scale (Triangles)."""
    ranges = [
        QgsRendererRange(0.0, 0.1, make_triangle(QColor(29, 175, 175)), "0.0 - 0.1"),
        QgsRendererRange(0.1, 0.2, make_triangle(QColor(29, 139, 175)), "0.1 - 0.2"),
        QgsRendererRange(0.2, 0.3, make_triangle(QColor(29, 102, 175)), "0.2 - 0.3"),
        QgsRendererRange(0.3, 0.5, make_triangle(QColor(29, 65, 175)),  "0.3 - 0.5"),
        QgsRendererRange(0.5, 2.0, make_triangle(QColor(65, 29, 175)),  "0.5 - 2.0"),
        QgsRendererRange(2.0, 1e8, make_triangle(QColor(102, 29, 175)), "> 2.0"),
    ]
    renderer = QgsGraduatedSymbolRenderer(value_field, ranges)
    renderer.setMode(QgsGraduatedSymbolRenderer.Custom)
    layer.setRenderer(renderer)
    layer.triggerRepaint()

def apply_bfs_style(layer, value_field: str = "doserate_uSvh"):
    """
    Official German BfS (ODL-Info) 8-class color scale (Triangles, µSv/h) + No data.
    Colors extracted directly from official BfS map legend.
    """
    root = QgsRuleBasedRenderer.Rule(None)

    # 1. No data class (Gray #808080)
    no_data_rule = QgsRuleBasedRenderer.Rule(
        make_triangle(QColor("#808080")),
        filterExp=f'"{value_field}" IS NULL',
        label="No data"
    )
    root.appendChild(no_data_rule)

    # 2. BfS 8 classes
    rules = [
        (None, 0.080, QColor("#EAF7B0"), "< 0.080"),
        (0.080, 0.110, QColor("#C4E6B3"), "0.080 - 0.110"),
        (0.110, 0.140, QColor("#7ECBBA"), "0.110 - 0.140"),
        (0.140, 0.170, QColor("#43B3C4"), "0.140 - 0.170"),
        (0.170, 0.200, QColor("#2390BD"), "0.170 - 0.200"),
        (0.200, 0.400, QColor("#275FA7"), "0.200 - 0.400"),
        (0.400, 0.600, QColor("#142F82"), "0.400 - 0.600"),
    ]

    for lower, upper, color, label in rules:
        if lower is None:
            filt = f'"{value_field}" >= 0 AND "{value_field}" <= {upper}'
        else:
            filt = f'"{value_field}" > {lower} AND "{value_field}" <= {upper}'
        root.appendChild(QgsRuleBasedRenderer.Rule(make_triangle(color), filterExp=filt, label=label))

    # Highest class (> 0.600 µSv/h)
    root.appendChild(QgsRuleBasedRenderer.Rule(
        make_triangle(QColor("#8A018A")),
        filterExp=f'"{value_field}" > 0.600',
        label="> 0.600"
    ))

    layer.setRenderer(QgsRuleBasedRenderer(root))
    layer.triggerRepaint()
