from dataclasses import dataclass
from azure.ai.documentintelligence.models import (
    AnalyzeResult,
    DocumentTable,
    DocumentParagraph,
)
import io
from typing import Generator
from itertools import groupby

@dataclass(frozen=True)
class Coordinates:
    x: float
    y: float
    height: float
    width: float
    page: int

def convert_acu_bounds_to_syncfusion_bounds(acu_source: str) -> Coordinates:
    """
    ACU source/polygon are in this format:
    D(1,1.5417,2.1168,2.0586,2.1168,2.0586,2.2663,1.5417,2.2663)
    OR
    D(1,1.5417,2.1168,2.0586,2.1168,2.0586,2.2663,1.5417,2.2663);D(1,1.2472,2.2518,2.0586,2.2518,2.0586,2.4026,1.2472,2.4026);D(1,1.5463,2.3949,2.0626,2.3949,2.0626,2.5509,1.5463,2.5509)
    """
    polygons = acu_source[2:-1].split(");D(")
    upper_bound = [float(u) for u in polygons[0].split(",")]
    if len(polygons) > 1:
        lower_bound = [float(u) for u in polygons[-1].split(",")]
    else:
        lower_bound = upper_bound 
    return convert_di_bounds_to_syncfusion_bounds(int(upper_bound[0]), [
        *upper_bound[1:5],
        *lower_bound[5:],
    ])

def convert_di_bounds_to_syncfusion_bounds(
    page_num: int, polygon: list[float]
) -> Coordinates:
    if len(polygon) != 8:
        raise ValueError(
            f"Invalid polygon structure: {polygon}"
        )

    # Polygon format specifies four points of a bounding box as [x1, y1, x2, y2, x3, y3, x4, y4]
    # Convert x and y coordinates from inches to pixels (multiply by 96)
    x_coords = [p * 96 for p in polygon[0::2]]
    y_coords = [p * 96 for p in polygon[1::2]]

    width = max(x_coords) - min(x_coords)
    height = max(y_coords) - min(y_coords)
    return Coordinates(
        x=x_coords[0],
        y=y_coords[0],
        height=height,
        width=width,
        page=page_num,
    )


def convert_di_result_to_html(
    di_result: AnalyzeResult, generate_after_page: int = 10
) -> Generator[str, None, None]:
    """
    Converts Document Intelligence's (DI) result to html string page by page.
    Uses paragraph role provided by DI to prepare relevant html tag:
    `title`
    `pageHeader`
    `sectionHeading`
    `pageNumber`
    `pageFooter`

    Uses `columnHeader` kind property of table cell to provide
    table headers
    Uses `footnotes` from table to add footnotes below table.
    """
    para_table_list: list[tuple[DocumentTable | DocumentParagraph, int]] = []
    if di_result.tables:
        para_table_list.extend(
            [(t, i) for i, t in enumerate(di_result.tables)]
        )
    if di_result.paragraphs:
        if di_result.tables:
            table_page_ys = [
                (   t.bounding_regions[0].page_number,
                    min(t.bounding_regions[0].polygon[1::2]),
                    max(t.bounding_regions[-1].polygon[1::2]),
                )
                for t in di_result.tables
            ]
        if table_page_ys:
            para_table_list.extend(
                [
                    (para, i)
                    for i, para in enumerate(di_result.paragraphs)
                    if not any(
                        para.bounding_regions[0].page_number == pg
                        and para.bounding_regions[0].polygon[1] >= ty1
                        and para.bounding_regions[-1].polygon[-1] <= ty2
                        for (pg, ty1, ty2) in table_page_ys
                    )
                ]
            )
        else:
            para_table_list.extend(
                [(para, i) for i, para in enumerate(di_result.paragraphs)]
            )

    para_table_list.sort(
        key=lambda x: (
            x[0].bounding_regions[0].page_number,
            x[0].bounding_regions[0].polygon[1],
        )
    )
    html_strs = io.StringIO()
    (
        lt,
        gt,
        slash,
        eq,
        quot,
        spc,
        h1,
        h2,
        h3,
        p,
        footer,
        div,
        table,
        tr,
        td,
        th,
        small,
        ul,
        li,
    ) = (
        "<",
        ">",
        "/",
        "=",
        '"',
        " ",
        "h1",
        "h2",
        "h3",
        "p",
        "footer",
        "div",
        "table",
        "tr",
        "td",
        "th",
        "small",
        "ul",
        "li",
    )

    def append_tag(
        buffer: io.StringIO,
        tag_name: str,
        inner_html: str | None = None,
        **attribs,
    ):
        open_tag(buffer, tag_name, **attribs)
        if inner_html:
            buffer.write(inner_html)
        close_tag(buffer, tag_name)

    def open_tag(buffer: io.StringIO, tag_name: str, **attribs):
        buffer.write(lt)
        buffer.write(tag_name)
        buffer.write(spc)
        if attribs:
            for k, v in attribs.items():
                buffer.write(k)
                buffer.write(eq)
                buffer.write(quot)
                buffer.write(v)
                buffer.write(quot)
        buffer.write(gt)

    def close_tag(buffer: io.StringIO, tag_name: str):
        buffer.write(lt)
        buffer.write(slash)
        buffer.write(tag_name)
        buffer.write(gt)

    page_groups = groupby(para_table_list, key=lambda x: x[0].bounding_regions[0].page_number)
    chunk_pages = 0
    for page_num, grp in page_groups:
        open_tag(html_strs, div, id=f"pg{page_num}")
        for item, index in grp:
            if hasattr(item, "cells"):
                if item.footnotes:
                    open_tag(html_strs, div)
                open_tag(html_strs, table, id=f"t{index}", border="1")
                row_index = 0
                open_tag(html_strs, tr)
                for cell in item.cells:
                    if cell.row_index != row_index:
                        row_index = cell.row_index
                        close_tag(html_strs, tr)
                        open_tag(html_strs, tr)
                    attributes = {"id": f"t{index}c{cell.row_index}.{cell.column_index}"}
                    if cell.row_span:
                        attributes["rowspan"] = str(cell.row_span)
                    if cell.column_span:
                        attributes["colspan"] = str(cell.column_span)
                    if cell.kind == "columnHeader":
                        append_tag(html_strs, th, str(cell.content), **attributes)
                    else:
                        append_tag(html_strs, td, str(cell.content), **attributes)
                close_tag(html_strs, tr)
                close_tag(html_strs, table)
                if item.footnotes:
                    open_tag(
                        html_strs, ul, id=f"ft{index}", **{"class": "footnotes"}
                    )
                    for ft in item.footnotes:
                        append_tag(html_strs, li, str(ft.content))
                    close_tag(html_strs, ul)
                    close_tag(html_strs, div)
            else:
                if not item.content:
                    continue
                if item.role == "title":
                    append_tag(
                        html_strs, h1, str(item.content), id=f"p{str(index)}"
                    )
                elif item.role == "pageHeader":
                    append_tag(
                        html_strs, h2, str(item.content), id=f"p{str(index)}"
                    )
                elif item.role == "sectionHeading":
                    append_tag(
                        html_strs, h3, str(item.content), id=f"p{str(index)}"
                    )
                elif item.role == "pageFooter":
                    append_tag(
                        html_strs, footer, str(item.content), id=f"p{str(index)}"
                    )
                elif item.role == "pageNumber":
                    append_tag(
                        html_strs, small, f"[{item.content}]", id=f"p{str(index)}"
                    )
                else:
                    append_tag(
                        html_strs, p, str(item.content), id=f"p{str(index)}"
                    )
        close_tag(html_strs, div)
        chunk_pages += 1
        if chunk_pages >= generate_after_page:
            yield html_strs.getvalue()
            html_strs.close()
            html_strs = io.StringIO()
            chunk_pages = 0
    residue = html_strs.getvalue()
    html_strs.close()
    if residue:
        yield residue