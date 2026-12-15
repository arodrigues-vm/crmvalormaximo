"""Ficha de apresentação do imóvel em PDF (F4-08, D-58): para dar a clientes. Mostra o imóvel e o contacto do
consultor; **nunca** mostra proprietários, morada exata (rua e número), documentos ou observações internas."""

import io
import logging
from xml.sax.saxutils import escape

from django.utils import timezone

from apps.localizacao.morada import texto_localizacao

from .catalogo import colunas
from .ficheiros import LOGOTIPO, _texto

CARACTERISTICAS = [
    "operacao", "estado_comercializacao", "condicao_fisica", "area_util", "area_bruta_privativa", "area_terreno",
    "quartos", "suites", "salas", "casas_banho", "piso", "elevador", "lugares_estacionamento", "garagem", "piscina",
    "cozinha", "climatizacao", "ano_construcao", "certificado_energetico",
]  # fmt: skip
logger = logging.getLogger(__name__)
AREAS = {"area_util", "area_bruta_privativa", "area_terreno"}


def _valor(imovel, chave):
    v = getattr(imovel, chave)
    if v is None or v == "":
        return None
    if chave in AREAS:
        return f"{_texto(v)} m²"
    if hasattr(v, "nome"):
        return v.nome
    return _texto(v)


def gerar(imovel) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    azul = colors.HexColor("#0B1F3A")
    base = ParagraphStyle("b", fontName="Helvetica", fontSize=9.5, leading=13)
    titulo = ParagraphStyle("t", parent=base, fontName="Helvetica-Bold", fontSize=16, leading=20, textColor=azul)
    preco = ParagraphStyle("p", parent=base, fontName="Helvetica-Bold", fontSize=14, leading=18,
                           textColor=colors.HexColor("#9A7B2F"))  # fmt: skip
    sub = ParagraphStyle("s", parent=base, fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=azul,
                         spaceBefore=8, spaceAfter=4)  # fmt: skip
    nomes = {k: c.nome for k, c in colunas("imoveis").items()}
    elementos = []
    cab = [Image(str(LOGOTIPO), width=30 * mm, height=23.7 * mm)] if LOGOTIPO.exists() else [""]
    cab.append(Paragraph(f"Ficha do imóvel<br/><font size=9>Referência {escape(imovel.referencia or '')}</font>",
                         titulo))  # fmt: skip
    t = Table([cab], colWidths=[36 * mm, None])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    elementos += [t, Spacer(1, 6 * mm)]

    if imovel.fotografia:
        try:
            with imovel.fotografia.open("rb") as f:
                from PIL import Image as PILImage

                im = PILImage.open(f).convert("RGB")
                im.thumbnail((1600, 1600))
                tmp = io.BytesIO()
                im.save(tmp, "JPEG", quality=85)
                tmp.seek(0)
                largura = 186 * mm
                altura = largura * im.height / im.width
                if altura > 110 * mm:
                    largura, altura = largura * 110 * mm / altura, 110 * mm
                elementos += [Image(tmp, width=largura, height=altura), Spacer(1, 4 * mm)]
        except Exception:  # noqa: BLE001 — sem fotografia legível, a ficha sai sem ela
            logger.warning("Ficha do imóvel %s sem fotografia (não foi possível ler).", imovel.pk, exc_info=True)

    designacao = " ".join(x for x in [getattr(imovel.tipo, "nome", ""), getattr(imovel.tipologia, "nome", "")] if x)
    local = [imovel.localidade]
    local.append(texto_localizacao(imovel.concelho, imovel.freguesia))
    elementos.append(Paragraph(escape(designacao or "Imóvel"), titulo))
    elementos.append(Paragraph(escape(" · ".join(x for x in local if x)), base))
    if imovel.preco is not None:
        elementos.append(Paragraph(escape(_texto(imovel.preco, "moeda")), preco))

    linhas = [(nomes.get(k, k), _valor(imovel, k)) for k in CARACTERISTICAS]
    linhas = [(n, v) for n, v in linhas if v is not None]
    if linhas:
        elementos.append(Paragraph("Características", sub))
        pares = [[Paragraph(escape(n), base), Paragraph(f"<b>{escape(v)}</b>", base)] for n, v in linhas]
        metade = (len(pares) + 1) // 2
        esquerda, direita = pares[:metade], pares[metade:]
        tabela = [a + (direita[i] if i < len(direita) else ["", ""]) for i, a in enumerate(esquerda)]
        tc = Table(tabela, colWidths=[45 * mm, 48 * mm, 45 * mm, 48 * mm])
        tc.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#D0D5DD")),
                                ("VALIGN", (0, 0), (-1, -1), "TOP")]))  # fmt: skip
        elementos.append(tc)
    if imovel.descricao:
        elementos.append(Paragraph(escape(nomes.get("descricao", "Descrição")), sub))
        elementos.append(Paragraph(escape(imovel.descricao).replace("\n", "<br/>"), base))
    r = imovel.responsavel
    if r:
        contacto = [r.nome, r.email, getattr(r, "telefone", "")]
        elementos.append(Paragraph("Contacto", sub))
        elementos.append(Paragraph(escape(" · ".join(x for x in contacto if x)), base))

    def rodape(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.drawString(12 * mm, 8 * mm, f"Valor Máximo — Soluções Imobiliárias · {timezone.localdate():%d/%m/%Y}")
        canvas.drawRightString(A4[0] - 12 * mm, 8 * mm, f"Página {doc.page}")
        canvas.restoreState()

    saida = io.BytesIO()
    margens = {"leftMargin": 12 * mm, "rightMargin": 12 * mm, "topMargin": 12 * mm, "bottomMargin": 16 * mm}
    doc = SimpleDocTemplate(saida, pagesize=A4, title=f"Ficha {imovel.referencia}", author="Valor Máximo", **margens)
    doc.build(elementos, onFirstPage=rodape, onLaterPages=rodape)
    return saida.getvalue()
