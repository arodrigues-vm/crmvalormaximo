"""Geração dos ficheiros (Excel, CSV, PDF) em memória: nada fica guardado em disco no servidor (F4-08)."""

import csv
import io
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

from django.utils import timezone

LOGOTIPO = Path(__file__).parent / "recursos" / "logotipo.jpg"
TIPOS = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv; charset=utf-8",
    "pdf": "application/pdf",
}


def _texto(v, tipo=None):
    """Valor em texto à portuguesa (CSV e PDF)."""
    if v is None or v == "":
        return ""
    if isinstance(v, bool):
        return "Sim" if v else "Não"
    if isinstance(v, Decimal | int | float):
        if tipo == "moeda":
            return f"{Decimal(v):,.2f} €".replace(",", " ").replace(".", ",")
        s = f"{v:,}" if isinstance(v, int) else f"{Decimal(v):,.2f}"
        return s.replace(",", " ").replace(".", ",")
    if isinstance(v, datetime):
        return v.strftime("%d/%m/%Y %H:%M")
    if isinstance(v, date):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, time):
        return v.strftime("%H:%M")
    return str(v)


def xlsx(titulo, colunas, linhas, totais, descricao) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = titulo[:31] or "Relatório"
    ws.append([titulo])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([descricao])
    ws.append([])
    ws.append([c.nome for c in colunas])
    cab = 4
    for cel in ws[cab]:
        cel.font = Font(bold=True, color="FFFFFF")
        cel.fill = PatternFill("solid", fgColor="0B1F3A")
    for r in linhas:
        ws.append([("Sim" if v else "Não") if isinstance(v, bool) else v for v in r])
    if any(t is not None for t in totais):
        ws.append(["Total" if i == 0 and t is None else t for i, t in enumerate(totais)])
        for cel in ws[ws.max_row]:
            cel.font = Font(bold=True)
    formatos = {"moeda": '#,##0.00 "€"', "numero": "#,##0.##", "data": "DD/MM/YYYY", "momento": "DD/MM/YYYY HH:MM",
                "hora": "HH:MM"}  # fmt: skip
    for i, c in enumerate(colunas, start=1):
        letra = get_column_letter(i)
        if c.tipo in formatos:
            for (cel,) in ws.iter_rows(min_row=cab + 1, min_col=i, max_col=i):
                cel.number_format = formatos[c.tipo]
        largura = max([len(c.nome)] + [len(_texto(r[i - 1], c.tipo)) for r in linhas[:500]] + [8])
        ws.column_dimensions[letra].width = min(largura + 2, 60)
    ws.freeze_panes = ws.cell(row=cab + 1, column=1)
    ws.auto_filter.ref = f"A{cab}:{get_column_letter(len(colunas))}{cab + len(linhas)}"
    saida = io.BytesIO()
    wb.save(saida)
    return saida.getvalue()


def csv_(titulo, colunas, linhas, totais, descricao) -> bytes:
    """Separador «;» e BOM para o Excel português abrir bem os acentos."""
    s = io.StringIO()
    w = csv.writer(s, delimiter=";")
    w.writerow([c.nome for c in colunas])
    for r in linhas:
        w.writerow([_texto(v, c.tipo).replace(" €", "") if c.tipo == "moeda" else _texto(v, c.tipo)
                    for v, c in zip(r, colunas, strict=True)])  # fmt: skip
    return ("﻿" + s.getvalue()).encode("utf-8")


def _cabecalho_pdf(canvas, doc, titulo, descricao):
    from reportlab.lib.units import mm

    canvas.saveState()
    largura, altura = doc.pagesize
    if LOGOTIPO.exists():
        canvas.drawImage(str(LOGOTIPO), 12 * mm, altura - 26 * mm, width=22 * mm, height=17.4 * mm)
    canvas.setFont("Helvetica-Bold", 13)
    canvas.drawString(38 * mm, altura - 16 * mm, titulo[:110])
    canvas.setFont("Helvetica", 8)
    canvas.drawString(38 * mm, altura - 21 * mm, descricao[:180])
    canvas.drawRightString(largura - 12 * mm, 8 * mm, f"Página {doc.page}")
    canvas.drawString(12 * mm, 8 * mm, "Valor Máximo — Soluções Imobiliárias · documento interno")
    canvas.restoreState()


def pdf(titulo, colunas, linhas, totais, descricao) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, TableStyle

    pequeno = ParagraphStyle("p", fontName="Helvetica", fontSize=7, leading=8.5)
    negrito = ParagraphStyle("n", parent=pequeno, fontName="Helvetica-Bold", textColor=colors.white)
    direita = ParagraphStyle("d", parent=pequeno, alignment=2)

    def cel(v, c, estilo=None):
        from xml.sax.saxutils import escape

        st = estilo or (direita if c.tipo in ("moeda", "numero") else pequeno)
        return Paragraph(escape(_texto(v, c.tipo)), st)

    dados = [[Paragraph(c.nome, negrito) for c in colunas]]
    dados += [[cel(v, c) for v, c in zip(r, colunas, strict=True)] for r in linhas]
    tem_totais = any(t is not None for t in totais)
    if tem_totais:
        pares = zip(totais, colunas, strict=True)
        dados.append([cel(t, c) if t is not None else Paragraph("", pequeno) for t, c in pares])
    pagina = landscape(A4)
    util = pagina[0] - 24 * mm
    pesos = [3 if c.tipo == "texto" else 2 for c in colunas]
    larguras = [util * p / sum(pesos) for p in pesos]
    t = LongTable(dados, colWidths=larguras, repeatRows=1)
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1F3A")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#D0D5DD")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F6F8")]),
    ]
    if tem_totais:
        estilo.append(("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#0B1F3A")))
    t.setStyle(TableStyle(estilo))
    saida = io.BytesIO()
    doc = SimpleDocTemplate(saida, pagesize=pagina, leftMargin=12 * mm, rightMargin=12 * mm, topMargin=30 * mm,
                            bottomMargin=14 * mm, title=titulo, author="CRM Valor Máximo")  # fmt: skip
    rodape = [Paragraph(f"{len(linhas)} registos · gerado em {timezone.localtime():%d/%m/%Y %H:%M}", pequeno)]
    doc.build([t, *rodape], onFirstPage=lambda c, d: _cabecalho_pdf(c, d, titulo, descricao),
              onLaterPages=lambda c, d: _cabecalho_pdf(c, d, titulo, descricao))  # fmt: skip
    return saida.getvalue()


GERADORES = {"xlsx": xlsx, "csv": csv_, "pdf": pdf}
