#!/usr/bin/env python3
"""Gera o tutorial ilustrado em PDF (PT-BR) do MK-Viral-Assembly.

Uso:
    python3 docs/tutorial/build_tutorial_pt_br.py [--out Tutorial_MK-Viral-Assembly_PT-BR.pdf]

Requer ReportLab (pip install reportlab). As capturas de tela da WebTool ficam
em docs/tutorial/img/ e a visão geral do fluxo em docs/images/.

Para atualizar o tutorial, edite o conteúdo neste arquivo (VERSION, REVISION e
as funções de cada seção) e gere o PDF novamente. O texto usa as fontes padrão
do PDF (Helvetica/Courier); caracteres fora do conjunto Windows-1252 são
recusados na geração para não virarem quadrados no PDF.
"""
import argparse
import os
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph,
                                Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

VERSION = "1.2.5"
REVISION = "dezembro de 2026"
AUTHOR = "Jean Nascimento"
REPO = "https://github.com/nascimento-jean/MK-Viral-Assembly"
URL_EXE = f"{REPO}/releases/latest/download/MK-Viral-Assembly-Setup.exe"
URL_DEB = f"{REPO}/releases/download/v{VERSION}/MK-Viral-Assembly-WebTool_{VERSION}_amd64.deb"
DEB = f"MK-Viral-Assembly-WebTool_{VERSION}_amd64.deb"

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, os.pardir, os.pardir))
IMG = os.path.join(HERE, "img")

NAVY = colors.HexColor("#0B2239")
COVER = colors.HexColor("#08233A")
TEAL = colors.HexColor("#0F8B7F")
TEAL_SOFT = colors.HexColor("#EEF6F4")
LIME = colors.HexColor("#B5E35F")
CYAN = colors.HexColor("#14ADA6")
TEXT = colors.HexColor("#2B3A42")
MUTED = colors.HexColor("#6B7B83")
GRID = colors.HexColor("#D3DDE1")
ZEBRA = colors.HexColor("#F4F7F8")
RED, RED_SOFT = colors.HexColor("#D64545"), colors.HexColor("#FBE8E8")
AMBER, AMBER_SOFT = colors.HexColor("#E3A008"), colors.HexColor("#FFF6E0")

PAGE_W, PAGE_H = A4
MARGIN_X = 57
CONTENT_W = PAGE_W - 2 * MARGIN_X


# --------------------------------------------------------------------------- #
# Estilos e utilitários
# --------------------------------------------------------------------------- #
def check_text(text):
    """Recusa caracteres que as fontes padrão do PDF não desenham."""
    try:
        text.encode("cp1252")
    except UnicodeEncodeError as exc:
        bad = text[exc.start:exc.end]
        sys.exit(f"Caractere sem suporte na fonte do PDF: {bad!r} em: {text[:80]!r}")
    return text


ST = {
    "body": ParagraphStyle("body", fontName="Helvetica", fontSize=9.5, leading=13.6,
                           textColor=TEXT, spaceAfter=5),
    "small": ParagraphStyle("small", fontName="Helvetica", fontSize=8.2, leading=11,
                            textColor=TEXT),
    "caption": ParagraphStyle("caption", fontName="Helvetica", fontSize=8, leading=10,
                              textColor=MUTED, alignment=TA_CENTER, spaceBefore=3, spaceAfter=8),
    "h1": ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=23, leading=28,
                         textColor=NAVY, spaceBefore=4, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=14, leading=18,
                         textColor=TEAL, spaceBefore=10, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Helvetica", fontSize=8.3, leading=10.8,
                           textColor=TEXT),
    "cellh": ParagraphStyle("cellh", fontName="Helvetica-Bold", fontSize=8.3, leading=10.8,
                            textColor=colors.white),
    "ctitle": ParagraphStyle("ctitle", fontName="Helvetica-Bold", fontSize=9.6, leading=12.5,
                             textColor=NAVY, spaceAfter=2),
    "cbody": ParagraphStyle("cbody", fontName="Helvetica", fontSize=8.9, leading=12.4,
                            textColor=TEXT),
    "bullet": ParagraphStyle("bullet", fontName="Helvetica", fontSize=9.3, leading=13,
                             textColor=TEXT, leftIndent=12, bulletIndent=2, spaceAfter=1.5),
    "code": ParagraphStyle("code", fontName="Courier", fontSize=8.1, leading=10.6,
                           textColor=colors.HexColor("#1F2D35")),
}


def P(text, style="body"):
    return Paragraph(check_text(text), ST[style] if isinstance(style, str) else style)


def code(text):
    """Trecho inline em fonte monoespaçada."""
    return f'<font name="Courier" color="#1F4E5A">{text}</font>'


def link(url, text=None):
    return f'<a href="{url}" color="#0F8B7F"><u>{text or url}</u></a>'


def bullets(items, style="bullet"):
    return [Paragraph(check_text(i), ST[style], bulletText="\u2022") for i in items]


def code_block(text):
    check_text(text)
    pre = Preformatted(text, ST["code"])
    t = Table([[pre]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F6F7")),
        ("BOX", (0, 0), (-1, -1), 0.5, GRID),
        ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return [t, Spacer(1, 6)]


def table(header, rows, widths, font_size=None):
    """Tabela com cabeçalho escuro e linhas alternadas; widths em frações."""
    cell, cellh = ST["cell"], ST["cellh"]
    if font_size:
        cell = ParagraphStyle("c2", parent=cell, fontSize=font_size, leading=font_size * 1.3)
        cellh = ParagraphStyle("h2c", parent=cellh, fontSize=font_size, leading=font_size * 1.3)
    data = [[Paragraph(check_text(h), cellh) for h in header]]
    data += [[c if isinstance(c, Flowable) else Paragraph(check_text(str(c)), cell) for c in r]
             for r in rows]
    t = Table(data, colWidths=[w * CONTENT_W for w in widths], repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, GRID),
        ("BOX", (0, 0), (-1, -1), 0.4, GRID),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ZEBRA))
    t.setStyle(TableStyle(style))
    return [t, Spacer(1, 8)]


def callout(title, body, kind="info"):
    bar, bg = {"info": (TEAL, TEAL_SOFT), "warn": (AMBER, AMBER_SOFT),
               "danger": (RED, RED_SOFT)}[kind]
    content = [P(title, "ctitle")]
    for part in (body if isinstance(body, list) else [body]):
        content.append(part if isinstance(part, Flowable) else P(part, "cbody"))
    t = Table([["", content]], colWidths=[4, CONTENT_W - 4])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, 0), bar), ("BACKGROUND", (1, 0), (1, 0), bg),
        ("LEFTPADDING", (0, 0), (0, 0), 0), ("RIGHTPADDING", (0, 0), (0, 0), 0),
        ("LEFTPADDING", (1, 0), (1, 0), 11), ("RIGHTPADDING", (1, 0), (1, 0), 11),
        ("TOPPADDING", (1, 0), (1, 0), 8), ("BOTTOMPADDING", (1, 0), (1, 0), 9),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return [Spacer(1, 4), KeepTogether(t), Spacer(1, 8)]


class Heading(Paragraph):
    """Título que entra no sumário e nos marcadores do PDF."""
    counter = 0

    def __init__(self, text, level):
        Heading.counter += 1
        self.toc_level, self.toc_text = level, text
        self.toc_key = f"sec{Heading.counter}"
        super().__init__(check_text(text), ST["h1" if level == 0 else "h2"])


def H1(text):
    return Heading(text, 0)


def H2(text):
    return Heading(text, 1)


class AnnotatedShot(Flowable):
    """Captura de tela com marcações numeradas fora da imagem.

    marks: lista de (número, x_px, y_px, lado) com lado 'L' ou 'R'; as
    coordenadas são da imagem original, em pixels a partir do canto superior
    esquerdo.
    """

    def __init__(self, path, marks, max_h=470):
        super().__init__()
        from reportlab.lib.utils import ImageReader
        self.path, self.marks = path, marks
        self.iw, self.ih = ImageReader(path).getSize()
        gutter = 34
        self.img_w = min(CONTENT_W - 2 * gutter, max_h * self.iw / self.ih)
        self.img_h = self.img_w * self.ih / self.iw
        self.img_x = (CONTENT_W - self.img_w) / 2
        self.width, self.height = CONTENT_W, self.img_h + 4

    def wrap(self, *_):
        return self.width, self.height

    def draw(self):
        c, s = self.canv, self.img_w / self.iw
        y0 = 2
        c.drawImage(self.path, self.img_x, y0, self.img_w, self.img_h)
        c.setStrokeColor(GRID)
        c.setLineWidth(0.6)
        c.rect(self.img_x, y0, self.img_w, self.img_h)
        for n, px, py, side in self.marks:
            tx, ty = self.img_x + px * s, y0 + self.img_h - py * s
            cx = self.img_x - 18 if side == "L" else self.img_x + self.img_w + 18
            c.setStrokeColor(TEAL)
            c.setLineWidth(1)
            c.line(cx, ty, tx, ty)
            c.setFillColor(TEAL)
            c.circle(tx, ty, 1.8, stroke=0, fill=1)
            c.setFillColor(LIME)
            c.setStrokeColor(NAVY)
            c.setLineWidth(0.9)
            c.circle(cx, ty, 8.5, stroke=1, fill=1)
            c.setFillColor(NAVY)
            c.setFont("Helvetica-Bold", 8.5)
            c.drawCentredString(cx, ty - 3, str(n))


def picture(path, width=CONTENT_W, caption=None):
    from reportlab.lib.utils import ImageReader
    iw, ih = ImageReader(path).getSize()
    out = [Image(path, width=width, height=width * ih / iw)]
    if caption:
        out.append(P(caption, "caption"))
    return out


# --------------------------------------------------------------------------- #
# Documento: páginas, cabeçalho, rodapé e sumário
# --------------------------------------------------------------------------- #
class TutorialDoc(BaseDocTemplate):
    def __init__(self, filename):
        super().__init__(filename, pagesize=A4, leftMargin=MARGIN_X, rightMargin=MARGIN_X,
                         topMargin=62, bottomMargin=58,
                         title=f"MK-Viral-Assembly {VERSION} - Tutorial de instalação e uso",
                         author=AUTHOR, subject="Manual ilustrado (PT-BR)",
                         creator="docs/tutorial/build_tutorial_pt_br.py")
        frame = Frame(MARGIN_X, 58, CONTENT_W, PAGE_H - 62 - 58, id="body",
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        cover = Frame(0, 0, PAGE_W, PAGE_H, id="cover")
        self.addPageTemplates([PageTemplate("cover", [cover], onPage=draw_cover),
                               PageTemplate("body", [frame], onPage=draw_page)])

    def afterFlowable(self, f):
        if isinstance(f, Heading):
            self.canv.bookmarkPage(f.toc_key)
            self.canv.addOutlineEntry(f.toc_text, f.toc_key, level=f.toc_level, closed=True)
            self.notify("TOCEntry", (f.toc_level, f.toc_text, self.page, f.toc_key))


def draw_page(c, doc):
    c.saveState()
    c.setFont("Helvetica", 7.6)
    c.setFillColor(TEAL)
    c.drawString(MARGIN_X, PAGE_H - 34, "MK-VIRAL-ASSEMBLY | TUTORIAL DE INSTALAÇÃO E USO")
    c.setFillColor(MUTED)
    c.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 34, f"Versão {VERSION} \u00b7 {AUTHOR}")
    c.setStrokeColor(GRID)
    c.setLineWidth(0.6)
    c.line(MARGIN_X, PAGE_H - 42, PAGE_W - MARGIN_X, PAGE_H - 42)
    c.line(MARGIN_X, 42, PAGE_W - MARGIN_X, 42)
    c.drawString(MARGIN_X, 30, f"Documento local \u00b7 revisão de {REVISION}")
    c.drawRightString(PAGE_W - MARGIN_X, 30, f"Página {doc.page}")
    c.restoreState()


def draw_cover(c, doc):
    c.saveState()
    c.setFillColor(COVER)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)
    c.setFillColor(CYAN)
    c.circle(PAGE_W - 120, PAGE_H - 125, 108, stroke=0, fill=1)
    c.setFillColor(LIME)
    c.circle(PAGE_W - 48, 92, 82, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica", 12)
    c.drawString(MARGIN_X, PAGE_H - 195, "MANUAL ILUSTRADO")
    c.setFont("Helvetica-Bold", 29)
    c.drawString(MARGIN_X, PAGE_H - 245, "MK-Viral-Assembly")
    c.setFont("Helvetica", 13.5)
    c.drawString(MARGIN_X, PAGE_H - 273, "Instalação, uso da WebTool e metadados")
    # cartão de versão
    x, y, w, h = 78, PAGE_H - 470, PAGE_W - 156, 62
    c.setFillColor(colors.white)
    c.rect(x, y, w, h, stroke=0, fill=1)
    c.setStrokeColor(GRID)
    c.line(x + w * 0.33, y + 10, x + w * 0.33, y + h - 10)
    c.line(x + w * 0.66, y + 10, x + w * 0.66, y + h - 10)
    cols = [("Versão documentada", VERSION), ("Revisão do tutorial", REVISION),
            ("Desenvolvedor do software e do tutorial", AUTHOR)]
    for i, (label, value) in enumerate(cols):
        cx = x + 12 + i * w * 0.33
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 7.4)
        c.drawString(cx, y + h - 22, label)
        c.setFillColor(NAVY)
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(cx, y + h - 41, value)
    c.restoreState()


def toc_block():
    toc = TableOfContents(dotsMinLevel=1)
    toc.tableStyle = TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
    ])
    toc.levelStyles = [
        ParagraphStyle("t0", fontName="Helvetica-Bold", fontSize=9.6, leading=12,
                       textColor=NAVY, spaceBefore=4, leftIndent=0),
        ParagraphStyle("t1", fontName="Helvetica", fontSize=8, leading=10,
                       textColor=TEXT, leftIndent=14),
    ]
    return toc


# --------------------------------------------------------------------------- #
# Conteúdo
# --------------------------------------------------------------------------- #
def s_apresentacao():
    return [
        H1("Apresentação"),
        P("O MK-Viral-Assembly é um pipeline reproduzível para montagem de genomas virais "
          "baseada em referência, a partir de leituras Illumina. A WebTool permite configurar "
          "entradas, parâmetros e relatórios sem escrever comandos."),
        P("O fluxo executa validação, controle de qualidade, alinhamento, corte opcional de "
          "primers, chamada de variantes, construção do consenso e relatórios. As etapas "
          "opcionais incluem Nextclade, confirmação por BLAST, Kraken2, depleção do hospedeiro, "
          "anotação funcional com SnpEff e geração de arquivos de submissão ao GISAID."),
        *picture(os.path.join(ROOT, "docs", "images", "pipeline_overview.png"),
                 caption="Visão geral do fluxo analítico do MK-Viral-Assembly."),
        *callout("Para quem este tutorial foi escrito",
                 "Profissionais de laboratórios, vigilância genômica, saúde pública, pesquisa e "
                 "diagnóstico que precisam instalar e executar a ferramenta com segurança."),
        H2("Privacidade e funcionamento local"),
        P("FASTQs, referências, bancos e resultados permanecem no computador. A internet é "
          "necessária na preparação inicial e para downloads ou atualizações de alguns "
          "componentes, como datasets Nextclade e o banco BLAST."),
    ]


def s_novidades():
    return [
        H1(f"Novidades da versão {VERSION}"),
        *bullets([
            "Limiares independentes para comprimento mínimo após o corte de primers, consenso e "
            f"variantes ({code('--trim_min_len')}, {code('--consensus_min_freq')} e "
            f"{code('--variant_min_freq')}).",
            f"Amostras Illumina single-end na samplesheet e coluna {code('sample_type')} para "
            "identificar controles.",
            "Índice BWA criado uma vez por referência e reutilizado pelas amostras.",
            "Saída VCF, cobertura por amplicon e integridade de regiões codificantes.",
            "Novas abas <b>Amplicons</b>, <b>Coding QC</b> e <b>Variant Calls</b> no dashboard.",
            "BLAST corrigido para todos os consensos em Single e Mixed Virus Analysis, com status "
            "explícito de falha.",
            f"{code('NC_001477')} e {code('NC_001477.1')} são equivalentes no cálculo de "
            "amplicons quando a correspondência é única.",
            f"{code('metadata_&lt;virus&gt;.xlsx')} simplificada: sem colunas vazias de origem da "
            "tipagem e de alertas; os alertas ficam no log da execução.",
        ]),
        *callout("Regra de interpretação",
                 "Um dropout, CDS para revisão ou BLAST divergente pede inspeção técnica. O aviso "
                 "não invalida automaticamente toda a execução."),
        H2("Nesta revisão do tutorial"),
        P(f"O software documentado continua sendo a versão {VERSION}. Esta revisão corrige e "
          "completa o texto:"),
        *bullets([
            "Referências, GFF3 e esquemas de primers dos nove vírus do catálogo agora "
            f"acompanham o programa, na pasta {code('resources/')}. O modo Mixed funciona logo "
            "após a instalação, sem editar caminhos.",
            "Novo capítulo <b>Catálogo de vírus</b>, usado pelo modo Mixed para preencher "
            "referência, BED, GFF3 e dataset Nextclade de cada vírus.",
            "Campos <b>Primer BED</b> e <b>Anotação GFF3</b> do modo Single descritos na tela e "
            "no exemplo de linha de comando.",
            f"Samplesheet com a coluna {code('sample_type')} e amostras single-end.",
            "Anotação funcional (SnpEff / SnpSift) incluída nas etapas opcionais.",
            "Lista completa de aliases do Nextclade, estrutura de resultados e novos itens em "
            "Solução de problemas.",
        ]),
        H2("Instaladores desta versão"),
        *table(["Sistema", "Arquivo obrigatório", "Opcional", "Download"], [
            ["Windows 10/11", "MK-Viral-Assembly-Setup.exe", ".exe.sha256",
             link(URL_EXE, "Baixar instalador Windows")],
            ["Ubuntu 22.04/24.04", DEB, ".deb.sha256",
             link(URL_DEB, f"Baixar pacote Ubuntu {VERSION}")],
        ], [0.17, 0.39, 0.13, 0.31]),
    ]


def s_instalacao():
    return [
        H1("Instalação do MK-Viral-Assembly"),
        P("A WebTool é o caminho recomendado para usuários iniciantes. Escolha somente a seção "
          "do seu sistema operacional."),
        H2("Antes de instalar"),
        *table(["Item", "Recomendação"], [
            ["Sistema", "Windows 10/11 64 bits ou Ubuntu 22.04/24.04 amd64"],
            ["Memória", "16 GB recomendados; 8 GB para lotes pequenos"],
            ["Armazenamento", "30 GB livres para o aplicativo, além dos FASTQs, resultados e bancos"],
            ["Internet", "Obrigatória na preparação inicial"],
            ["Permissão", "Senha de administrador para instalar componentes do sistema"],
        ], [0.25, 0.75]),
        *callout("Download correto",
                 f"Use somente a página oficial: {link(REPO + '/releases/latest', 'github.com/nascimento-jean/MK-Viral-Assembly/releases/latest')}. "
                 "O arquivo .sha256 serve apenas para conferir a integridade; ele não é "
                 "necessário para executar o instalador."),
        H2("O que a primeira abertura prepara"),
        *bullets([
            "Código da versão correspondente do MK-Viral-Assembly.",
            "Nextflow, Java, Node.js e ambientes Conda isolados.",
            "Componentes gráficos necessários à WebTool.",
        ]),
        P("Mantenha a janela aberta, o computador ligado e a internet conectada até a interface "
          "aparecer."),
    ]


def s_windows():
    return [
        H1("Windows 10/11: instalação"),
        H2("Passo a passo"),
        *table(["Etapa", "O que fazer"], [
            ["1", link(URL_EXE, "Clique aqui para baixar MK-Viral-Assembly-Setup.exe diretamente.")],
            ["2", "Dê dois cliques no instalador e avance. O SmartScreen pode mostrar \u201cEditor "
                  "desconhecido\u201d; confirme a origem oficial e use <b>Mais informações</b> e "
                  "depois <b>Executar assim mesmo</b>."],
            ["3", "Mantenha marcada a opção para abrir o programa ao concluir."],
            ["4", "Autorize como administrador se o Windows precisar ativar WSL 2 ou instalar Ubuntu."],
            ["5", "Se houver solicitação de reinicialização, reinicie e abra MK-Viral-Assembly pelo "
                  "menu Iniciar."],
            ["6", "Aguarde o preparo automático até a WebTool abrir."],
        ], [0.1, 0.9]),
        H2("Se o computador já tem WSL"),
        P("O inicializador detecta o WSL e uma distribuição Ubuntu compatível. Ele cria ambientes "
          "próprios para o MK-Viral-Assembly e não substitui sua instalação Conda existente. O "
          f"programa fica na pasta pessoal do Ubuntu, em {code('~/MK-Viral-Assembly')}."),
        H2("Se o computador não tem WSL"),
        P("O inicializador orienta a ativação do WSL 2 e do Ubuntu. Uma reinicialização pode ser "
          "necessária. Depois, basta abrir o aplicativo novamente para continuar."),
        H2("Verificação opcional do download"),
        *code_block("cd $HOME\\Downloads\n"
                    "(Get-FileHash .\\MK-Viral-Assembly-Setup.exe -Algorithm SHA256).Hash.ToLower()\n"
                    "Get-Content .\\MK-Viral-Assembly-Setup.exe.sha256"),
        *callout("Diagnóstico",
                 f"Consulte {code('%LOCALAPPDATA%\\MK-Viral-Assembly\\launcher.log')} se a "
                 "preparação não terminar."),
    ]


def s_ubuntu():
    return [
        H1("Ubuntu 22.04/24.04: instalação"),
        H2("Pela Central de Aplicativos"),
        *table(["Etapa", "O que fazer"], [
            ["1", link(URL_DEB, f"Clique aqui para baixar {DEB}.")],
            ["2", "Dê dois cliques no arquivo e abra com a Central de Aplicativos."],
            ["3", "Clique em Instalar e informe a senha do Ubuntu."],
            ["4", "Abra MK-Viral-Assembly no menu de aplicativos e clique em Continuar."],
            ["5", "Aguarde a preparação; ao terminar, a WebTool abre em janela própria."],
        ], [0.1, 0.9]),
        H2("Pelo Terminal"),
        *code_block(f"cd ~/Downloads\nsha256sum -c {DEB}.sha256\nsudo apt install ./{DEB}"),
        H2("Reinstalar a mesma versão"),
        *code_block(f"sudo apt install --reinstall ./{DEB}"),
        P("O pacote instala o inicializador e as dependências gráficas. Na primeira abertura, os "
          f"ambientes do pipeline são preparados em {code('~/.local/share/mk-viral-assembly/')}."),
        *callout("Diagnóstico",
                 f"Use {code('mk-viral-assembly --diagnose')}. Os logs ficam em "
                 f"{code('~/.local/state/mk-viral-assembly/')}."),
    ]


def s_primeira_abertura():
    return [
        H1("Primeira abertura e bancos de dados"),
        P("A preparação inicial costuma ser a etapa mais demorada. Ela ocorre uma vez por versão "
          "e cria um ambiente isolado."),
        *table(["Componente", "Como é obtido", "É reutilizado?"], [
            ["Ambientes Conda", "Baixados e preparados automaticamente", "Sim"],
            ["Nextclade", "Dataset obtido conforme o vírus ou alias", "Sim, em cache"],
            ["BLAST RefSeq Viral", "Baixado e construído automaticamente quando o BLAST é usado",
             "Sim; o banco é reconstruído quando passa de 7 dias"],
            ["Kraken2", "Não é baixado pela ferramenta", "Sim; o usuário seleciona a pasta existente"],
            ["Referências, BED e GFF3",
             f"Incluídos para os 9 vírus do catálogo (pasta {code('resources/')}); outros vírus "
             "e kits são fornecidos pelo laboratório", "Sim, instalados com o programa"],
        ], [0.24, 0.43, 0.33]),
        *callout("Kraken2",
                 "Você precisa obter e manter o banco no computador. Ative Kraken2 e selecione a "
                 "pasta raiz do banco na WebTool."),
        *callout("BLAST",
                 "Você não precisa ter o banco previamente. A ferramenta baixa, prepara, salva e "
                 "reutiliza o RefSeq Viral. A primeira execução pode demorar bastante."),
        H2("Quando a instalação está pronta?"),
        P("Quando a janela principal mostra a barra lateral, o cartão <b>Ambiente local \u00b7 "
          "operacional</b> e o formulário de <b>Nova análise</b>."),
    ]


def s_cli():
    return [
        H1("Uso pela linha de comando"),
        P("Esta seção é destinada a usuários que já trabalham com Terminal, servidores ou HPC. "
          "Usuários iniciantes podem seguir diretamente para a WebTool."),
        H2("Obter o pipeline"),
        *code_block(f"git clone {REPO}.git\ncd MK-Viral-Assembly"),
        H2("Requisitos"),
        *bullets(["Nextflow 24.04 ou mais recente.",
                  "Um perfil disponível: Docker, Singularity/Apptainer ou Conda/Mamba."]),
        H2("Exemplo de análise Single"),
        *code_block("nextflow run main.nf \\\n"
                    "  -profile conda \\\n"
                    "  --input /dados/lote/fastq \\\n"
                    "  --reference /dados/referencias/DENV2.fasta \\\n"
                    "  --primer_bed /dados/primers/DENV2.bed \\\n"
                    "  --gff /dados/anotacoes/DENV2.gff3 \\\n"
                    "  --virus DENV2 \\\n"
                    "  --metadata /dados/metadados/template_metadata.xlsx \\\n"
                    "  --nextclade true --nextclade_dataset denv2 \\\n"
                    "  --blast_id true \\\n"
                    "  --outdir /dados/resultados/DENV2_lote"),
        P(f"{code('--primer_bed')} e {code('--gff')} são opcionais: omita-os quando não houver "
          "BED de primers (dados shotgun ou de enriquecimento) ou anotação."),
        H2("Exemplo de análise Mixed"),
        *code_block("python3 bin/make_samplesheet.py \\\n"
                    "  --parent /dados/lote_misto \\\n"
                    "  --catalog assets/virus_catalog.tsv \\\n"
                    "  --out /dados/lote_misto/samplesheet.csv\n\n"
                    "nextflow run main.nf -profile conda \\\n"
                    "  --input /dados/lote_misto/samplesheet.csv \\\n"
                    "  --outdir /dados/resultados/lote_misto --nextclade true"),
        H2("Ajuda e parâmetros"),
        *code_block("nextflow run main.nf --help\n# detalhes completos: PARAMETERS.md"),
        *callout("Antes de dados reais",
                 "Execute o teste embutido descrito no README para confirmar Nextflow e o "
                 "mecanismo de execução."),
    ]


def s_entradas():
    return [
        H1("Preparação dos arquivos de entrada"),
        H2("FASTQ"),
        P("Na WebTool, no modo pasta e no gerador automático de samplesheet, cada amostra deve "
          "ter um R1 e um R2. Prefira .fastq.gz ou .fq.gz e identificadores únicos, sem espaços. "
          "Amostras single-end são aceitas apenas em uma samplesheet escrita à mão, deixando "
          f"{code('fastq_2')} vazio."),
        *table(["Situação", "Exemplo", "Conduta"], [
            ["Correto", "AMOSTRA01_R1.fastq.gz + AMOSTRA01_R2.fastq.gz", "Usar normalmente"],
            ["Correto", "AMOSTRA02_1.fq.gz + AMOSTRA02_2.fq.gz", "Usar normalmente"],
            ["Incompleto", "AMOSTRA03_R1.fastq.gz sem R2",
             "Corrigir, ou usar samplesheet se for single-end"],
            ["Ambíguo", "amostra final R1.fastq.gz", "Renomear sem espaços"],
            ["Duplicado", "Mesmo código em duas pastas", "Usar códigos únicos"],
            ["Controle negativo", "CN_Run01_R1.fastq.gz",
             f"Reconhecido pelo prefixo CN, ou marcado em {code('sample_type')}"],
        ], [0.2, 0.47, 0.33]),
        H2("Referência, BED e GFF3"),
        *table(["Arquivo", "Obrigatório?", "Para que serve"], [
            ["Referência FASTA", "<b>Sim</b>", "Guia do alinhamento e do consenso. Sem ela o "
                                               "pipeline para com erro."],
            ["Primer BED", "Não", "Corta os primers com o iVar e calcula a cobertura por amplicon. "
                                  "Use em dados de amplicons; omita em shotgun."],
            ["Anotação GFF3", "Não", "Anotação de aminoácidos, Coding QC e SnpEff."],
        ], [0.2, 0.15, 0.65]),
        *bullets([
            "A referência FASTA deve corresponder ao vírus, sorotipo e segmentos.",
            "O BED e o GFF3 precisam usar os mesmos nomes de sequência e as mesmas coordenadas da "
            f"referência. Exemplo: se o FASTA começa com {code('&gt;NC_001477.1')}, a primeira "
            f"coluna do BED deve ser {code('NC_001477.1')}.",
        ]),
        H2("Estrutura sugerida"),
        *code_block("/dados/lote_dengue/\n"
                    "    fastq/\n"
                    "    referencias/DENV2.fasta\n"
                    "    primers/DENV2.bed\n"
                    "    anotacoes/DENV2.gff3\n"
                    "    metadados/template_metadata.xlsx\n"
                    "    resultados/"),
        *callout("Referência incompatível",
                 "Pode produzir baixa cobertura, muitos Ns, divergência elevada e identificação "
                 "discordante. Confirme a referência antes de repetir a análise.", "warn"),
    ]


def s_catalogo():
    return [
        H1("Catálogo de vírus"),
        P(f"O arquivo {code('assets/virus_catalog.tsv')}, na pasta do MK-Viral-Assembly, guarda "
          "uma linha por vírus com a referência, o GFF3, o BED de primers e o dataset Nextclade. "
          "O gerador de samplesheet do modo Mixed (na WebTool e em "
          f"{code('bin/make_samplesheet.py')}) consulta o catálogo pelo nome de cada subpasta e "
          "preenche essas colunas para todas as amostras daquele vírus."),
        H2("Catálogo distribuído"),
        P(f"Os arquivos dos nove vírus abaixo acompanham o programa, na pasta {code('resources/')}. "
          "Não é preciso baixar nem configurar nada para usá-los."),
        *table(["Subpasta", "Referência", "Primers (BED)", "Nextclade"], [
            ["chikv", "NC_004162.2", "chikv.bed", "chikv"],
            ["denv1", "NC_001477.1", "denv_1_primers.bed", "denv1"],
            ["denv2", "NC_001474.2", "denv_2_primers.bed", "denv2"],
            ["denv3", "NC_001475.2", "denv_3_primers.bed", "denv3"],
            ["denv4", "NC_002640.1", "denv_4_primers.bed", "denv4"],
            ["orov", "OL689334.1 / OL689333.1 / OL689332.1 (L, M, S)", "OROV.bed", "orov"],
            ["sarscov2", "MN908947.3 (Wuhan-Hu-1)", "ARTIC 5.4.2", "sarscov2"],
            ["rsva", "RSVA", "RSVA.primer.bed", "rsv-a"],
            ["rsvb", "RSVB", "RSVB.primer.bed", "rsv-b"],
        ], [0.14, 0.44, 0.26, 0.16]),
        P(f"O arquivo {code('resources/README.md')} descreve a origem de cada arquivo e as "
          "correções feitas em relação ao conjunto original da CGLAB."),
        H2("Formato"),
        *code_block("virus   reference                 gff                      bed_file\n"
                    "denv1   ../resources/DENV1.fasta  ../resources/DENV1.gff3  ../resources/denv_1_primers.bed\n"
                    "zika    /home/usuario/refs/ZIKV.fasta"),
        P("As colunas são separadas por tabulação (ou vírgula); a quinta coluna, "
          f"{code('nextclade_dataset')}, foi omitida no exemplo. Linhas iniciadas por # são "
          "comentários. Os campos gff, bed_file e nextclade_dataset podem ficar vazios; nesse "
          "caso o pipeline usa o valor global da execução, se houver, ou pula a etapa para "
          "aquele vírus."),
        *table(["Coluna", "Conteúdo"], [
            ["virus", "Nome curto do vírus. Deve ser igual ao nome da subpasta dos FASTQs."],
            ["reference", "FASTA de referência (obrigatório)."],
            ["gff", "GFF3 de anotação (opcional)."],
            ["bed_file", "BED de primers (opcional)."],
            ["nextclade_dataset", "Alias ou nome completo do dataset Nextclade (opcional)."],
        ], [0.25, 0.75]),
        *callout("Caminhos relativos e completos",
                 "Um caminho relativo é lido a partir da pasta onde está o catálogo: "
                 f"{code('../resources/DENV1.fasta')} aponta para a pasta resources do programa, "
                 "em qualquer computador. Caminhos completos, como "
                 f"{code('/home/usuario/refs/ZIKV.fasta')}, também são aceitos.", "info"),
        H2("Usar outros arquivos ou outros vírus"),
        *bullets([
            "Para uma única análise com outro kit de primers ou outra referência, use os campos "
            "Referência FASTA global, Primer BED e Anotação GFF3 do modo Single, ou as opções "
            f"{code('--primer_bed')}, {code('--gff')} e {code('--reference')}.",
            "Para mudar o padrão de um vírus, edite a linha dele no catálogo.",
            "Para um vírus novo, acrescente uma linha e crie uma subpasta com o mesmo nome no lote.",
            "Confira que BED e GFF3 usam os mesmos nomes de sequência do FASTA.",
        ]),
        *callout("Subpasta fora do catálogo ou arquivo ausente",
                 "Subpastas cujo nome não aparece no catálogo são ignoradas. Se a referência, o "
                 "GFF3 ou o BED de um vírus não existir, esse vírus também é ignorado, com o aviso "
                 f"{code('file not found')} e o caminho procurado. Confira a contagem de amostras "
                 "por vírus antes de iniciar.", "warn"),
        *callout("Guarde uma cópia do catálogo editado",
                 "As atualizações do aplicativo reinstalam o catálogo e a pasta resources. Se você "
                 "editou o catálogo, mantenha uma cópia fora da pasta do programa e restaure-a "
                 f"depois de atualizar. Na linha de comando, a opção {code('--catalog')} aceita um "
                 "catálogo em qualquer pasta.", "warn"),
    ]


def s_metadados():
    return [
        H1("Modelo de metadados: baixar e preencher"),
        P("Os três formatos têm as mesmas 20 colunas. Use apenas um deles por execução."),
        H2("Na WebTool"),
        *bullets([
            "Abra <b>Nova análise</b>.",
            "No campo <b>Metadados</b>, clique em XLSX, CSV ou TSV ao lado de \u201cComece pelo "
            "modelo\u201d.",
            f"No Ubuntu, o arquivo é salvo em {code('~/Downloads')}.",
            "Preencha uma linha por amostra e depois selecione o arquivo concluído no campo "
            "Metadados.",
        ]),
        H2("No GitHub"),
        P(f"Use {code('assets/template_metadata.xlsx')}, {code('assets/template_metadata.csv')} "
          f"ou {code('assets/template_metadata.tsv')}."),
        H2("Qual formato escolher?"),
        *table(["Formato", "Quando escolher", "Cuidado"], [
            ["XLSX", "Mais fácil no Excel/LibreOffice", "Não renomeie as colunas; use uma única planilha"],
            ["CSV", "Integração simples com sistemas e scripts",
             "Vírgulas dentro de textos precisam ser tratadas pelo editor"],
            ["TSV", "Textos com muitas vírgulas", "Preserve a tabulação entre colunas"],
        ], [0.14, 0.4, 0.46]),
        *callout("Identificador crítico",
                 "<b>Código Amostra</b> deve ser exatamente igual ao identificador reconhecido nos "
                 "FASTQ ou na samplesheet. Uma diferença impede a associação entre metadados e "
                 "resultados.", "warn"),
    ]


def s_campos1():
    return [
        H1("Campos dos metadados \u2014 parte 1"),
        *table(["Coluna", "Como preencher", "Exemplo"], [
            ["Código Amostra", "Obrigatório. Identificador exato da amostra.", "DENV_001"],
            ["Vírus", "Nome ou código do vírus.", "Dengue / VSR"],
            ["Sorotipo", "Dengue: DENV1, DENV2, DENV3 ou DENV4.", "DENV2"],
            ["Subtipo", "VSR: A ou B.", "A"],
            ["Genótipo", "Genótipo/linhagem detalhada quando conhecido.", "III / A.D.1"],
            ["CT", "Valor de Ct, se disponível.", "24,7"],
            ["Município", "Município de origem/coleta conforme protocolo.", "Maceió"],
            ["UF município solicitante", "Sigla da unidade federativa.", "AL"],
            ["Data Coleta", "Preferir AAAA-MM-DD. O XLSX aceita data normal do Excel.", "2026-09-20"],
            ["Tipo Amostra", "Material clínico ou ambiental.", "Soro / swab"],
        ], [0.27, 0.53, 0.2]),
        *callout("Sorotipo e genótipo não são a mesma coisa",
                 "Para Dengue, Sorotipo contém DENV1 a DENV4; Genótipo pode conter I, II, III etc. "
                 "Para VSR, Subtipo contém A ou B; Genótipo preserva a linhagem detalhada."),
    ]


def s_campos2():
    return [
        H1("Campos dos metadados \u2014 parte 2"),
        *table(["Coluna", "Como preencher", "Exemplo"], [
            ["Idade", "Valor numérico da idade.", "8"],
            ["Tipo Idade", "Unidade: anos, meses ou dias.", "meses"],
            ["Sexo", "Feminino, Masculino ou vazio/ignorado conforme protocolo.", "Feminino"],
            ["Tecnologia de Sequenciamento", "Plataforma usada. Se vazio, GISAID usa Illumina.",
             "Illumina NextSeq 2000"],
            ["Submissor", "Identificador/nome do submitter no GISAID.", "laboratorio_exemplo"],
            ["Lab_Origem", "Laboratório que originou a amostra.", "LACEN-AL"],
            ["Lab_Submissão", "Laboratório que fará a submissão.", "LACEN-AL"],
            ["Endereço", "Endereço institucional usado na submissão.", "Maceió, AL, Brasil"],
            ["Autores", "Lista de autores responsáveis pela sequência.", "Nome A, Nome B"],
            ["Código da Região", "Código curto usado no nome da sequência.", "AL"],
        ], [0.27, 0.5, 0.23]),
        *callout("Para gerar o pacote GISAID",
                 "Além de Código Amostra e Data Coleta, preencha Submissor, Lab_Origem, "
                 "Lab_Submissão, Endereço, Autores e Código da Região. Para Dengue/VSR, a tipagem "
                 "obrigatória também precisa estar resolvida."),
    ]


def s_exemplos():
    return [
        H1("Exemplos de preenchimento"),
        H2("Dengue"),
        *table(["Código Amostra", "Vírus", "Sorotipo", "Genótipo", "Data Coleta", "Código da Região"],
               [["DENV_001", "Dengue", "DENV2", "III", "2026-09-20", "AL"]],
               [0.19, 0.13, 0.14, 0.14, 0.18, 0.22]),
        P("Se o BLAST identificar \u201cDengue virus 2\u201d e o metadado declarar DENV2, o "
          "Sorotipo final será DENV2. O genótipo III, quando fornecido pelo Nextclade, permanece "
          "separado."),
        H2("VSR"),
        *table(["Código Amostra", "Vírus", "Subtipo", "Genótipo", "Data Coleta", "Código da Região"],
               [["VSR_001", "VSR", "A", "A.D.1", "2026-09-21", "AL"]],
               [0.19, 0.13, 0.14, 0.14, 0.18, 0.22]),
        P("O campo obrigatório do GISAID recebe Subtipo A. A linhagem detalhada A.D.1 continua "
          "registrada em Genótipo."),
        H2("Antes de selecionar o arquivo"),
        *bullets([
            "Uma linha por amostra; sem linhas de exemplos, comentários ou títulos adicionais.",
            "Nenhum Código Amostra duplicado.",
            "Datas e códigos revisados.",
            "Colunas mantidas com os mesmos nomes.",
        ]),
        *callout("CSV e TSV", "Salve em UTF-8 para preservar acentos. O modelo fornecido já usa UTF-8."),
    ]


def s_tipagem():
    return [
        H1("Como a tipagem automática é decidida"),
        *table(["Situação", "Resultado no metadata_&lt;virus&gt;.xlsx", "GISAID automático"], [
            ["Nextclade/BLAST concordam e o metadado concorda",
             "Valor preenchido; Nome da Sequencia recebe o Virus name do GISAID",
             "Inclui, se os demais campos estiverem completos"],
            ["Há uma chamada analítica e não há valor declarado", "Usa a chamada analítica",
             "Inclui, se os demais campos estiverem completos"],
            ["Não há chamada analítica; o valor declarado é válido", "Usa o valor declarado",
             "Inclui, se os demais campos estiverem completos"],
            ["Nextclade e BLAST discordam", "Valor automático vazio; conflito registrado no log",
             "Não inclui a amostra"],
            ["Resultado analítico contradiz o metadado",
             "Valor automático vazio; conflito registrado no log", "Não inclui a amostra"],
            ["Não há valor analítico nem declarado", "Campo vazio; aviso registrado no log",
             "Não inclui a amostra"],
        ], [0.34, 0.38, 0.28]),
        *callout("Revisão obrigatória",
                 "Não ignore os avisos do log para forçar uma submissão. Confirme FASTQs, "
                 "referência, amostra, dataset, BLAST e registros laboratoriais; depois corrija a "
                 "fonte adequada e execute novamente.", "danger"),
        H2("Normalizações aceitas"),
        P("DENV-2, denv2 e \u201cDengue virus 2\u201d são normalizados para DENV2. Para VSR, A.D.1 "
          "e RSV-A indicam Subtipo A; o texto detalhado permanece em Genótipo."),
    ]


def s_interface():
    return [
        H1("Conhecendo a interface"),
        *picture(os.path.join(IMG, "webtool_interface.png"),
                 caption="Interface atual da WebTool. A barra lateral reúne as telas principais."),
        *table(["Tela", "Finalidade"], [
            ["Visão geral", "Resumo de execuções e amostras"],
            ["Nova análise", "Entradas, métodos e parâmetros"],
            ["Execuções", "Fila, progresso, log, parada e histórico"],
            ["Amostras", "Indicadores consolidados por amostra"],
            ["Resultados", "Dashboard, consenso, planilhas, variantes, MultiQC e Krona"],
        ], [0.3, 0.7]),
        *callout("Ambiente local",
                 "O cartão no canto inferior esquerdo deve mostrar \u201coperacional\u201d. Se "
                 "estiver desconectado, feche e abra o aplicativo e consulte Solução de problemas."),
    ]


def s_single():
    marks = [(1, 45, 168, "L"), (2, 46, 242, "L"), (3, 45, 341, "L"), (4, 45, 445, "L"),
             (5, 45, 550, "L"), (6, 745, 550, "R"), (7, 45, 654, "L"), (8, 332, 699, "R"),
             (9, 45, 798, "L")]
    return [
        H1("Configurar uma Single Analysis"),
        P("Use este modo quando todas as amostras usam o mesmo vírus e a mesma referência."),
        AnnotatedShot(os.path.join(IMG, "webtool_single.png"), marks, max_h=430),
        P("Os números ficam fora dos campos; cada linha termina no controle correspondente.",
          "caption"),
        *table(["Nº", "Campo", "Como preencher"], [
            ["1", "Nome da execução", "Nome curto e exclusivo."],
            ["2", "Single Analysis", "Mantenha selecionado."],
            ["3", "Pasta dos dados brutos", "Pasta com pares R1/R2. Obrigatório."],
            ["4", "Referência FASTA global", "FASTA do vírus/sorotipo. Obrigatório."],
            ["5", "Primer BED", "Opcional. BED de primers da mesma referência, para dados de amplicons."],
            ["6", "Anotação GFF3", "Opcional. Anotação da mesma referência (aminoácidos, Coding QC, SnpEff)."],
            ["7", "Metadados", "Arquivo preenchido em XLSX/CSV/TSV."],
            ["8", "Modelos", "Baixe XLSX, CSV ou TSV."],
            ["9", "Diretório de resultados", "Pasta com espaço suficiente."],
        ], [0.07, 0.3, 0.63], font_size=7.9),
    ]


def s_mixed():
    marks = [(1, 34, 158, "L"), (2, 735, 233, "R"), (3, 34, 330, "L"), (4, 52, 419, "L"),
             (5, 52, 523, "L"), (6, 717, 523, "R"), (7, 52, 594, "L"), (8, 717, 602, "R"),
             (9, 34, 700, "L"), (10, 322, 745, "R"), (11, 34, 843, "L")]
    return [
        H1("Configurar uma Mixed Virus Analysis"),
        P("Use este modo quando o lote contém vírus, sorotipos ou referências diferentes. A "
          "samplesheet define a referência, o BED, o GFF3 e o dataset de cada amostra."),
        AnnotatedShot(os.path.join(IMG, "webtool_mixed.png"), marks, max_h=380),
        P("Os números ficam fora dos campos; cada linha termina no controle correspondente.",
          "caption"),
        *table(["Nº", "Elemento", "Orientação"], [
            ["1", "Nome da execução", "Nome do lote."],
            ["2", "Mixed Virus Analysis", "Selecione este cartão."],
            ["3", "Samplesheet CSV", "Escolha uma existente ou gere abaixo."],
            ["4", "Gerador automático", "Cria a samplesheet pelas subpastas."],
            ["5", "Pasta-pai", "Uma subpasta por vírus, com o nome usado no catálogo."],
            ["6", "Salvar samplesheet em", "Local e nome do CSV."],
            ["7", "Catálogo automático", "Origem dos caminhos de referência, BED, GFF3 e dataset."],
            ["8", "Gerar e usar", "Cria, valida e seleciona o CSV; confira as amostras por vírus."],
            ["9", "Metadados", "Arquivo epidemiológico por amostra."],
            ["10", "Modelos", "Downloads XLSX/CSV/TSV."],
            ["11", "Diretório de resultados", "Pasta com espaço suficiente."],
        ], [0.07, 0.3, 0.63], font_size=7.6),
    ]


def s_samplesheet():
    return [
        H1("Samplesheet no modo Mixed"),
        H2("Estrutura sugerida"),
        *code_block("/dados/lote_misto/\n"
                    "    chikv/\n"
                    "        CHIKV_001_R1.fastq.gz\n"
                    "        CHIKV_001_R2.fastq.gz\n"
                    "    denv2/\n"
                    "        DENV2_001_R1.fastq.gz\n"
                    "        DENV2_001_R2.fastq.gz\n"
                    "    sarscov2/\n"
                    "        SC2_001_R1.fastq.gz\n"
                    "        SC2_001_R2.fastq.gz"),
        P("Os nomes das subpastas precisam existir no Catálogo de vírus. O catálogo distribuído "
          "traz chikv, denv1, denv2, denv3, denv4, orov, sarscov2, rsva e rsvb."),
        H2("Colunas da samplesheet"),
        *table(["Coluna", "Obrigatória", "Conteúdo"], [
            ["sample", "Sim", "Identificador único"],
            ["fastq_1", "Sim", "Caminho absoluto para R1 (ou para o único arquivo, se single-end)"],
            ["fastq_2", "Não", "Caminho absoluto para R2; vazio indica amostra single-end"],
            ["sample_type", "Não",
             "sample, negative_control ou positive_control. Vazio: amostra comum; prefixo CN "
             "indica controle negativo"],
            ["virus", "Recomendada", "Vírus e pasta de saída"],
            ["reference", "Sim, por linha ou global", "FASTA daquela amostra"],
            ["gff", "Não", "GFF3 compatível"],
            ["bed_file", "Não", "BED compatível; vazio usa o --primer_bed global, se houver"],
            ["nextclade_dataset", "Não", "Alias ou dataset apropriado"],
        ], [0.2, 0.2, 0.6]),
        P(f"O gerador automático cria as colunas sample, fastq_1, fastq_2, virus, reference, gff, "
          f"bed_file e nextclade_dataset, apenas para pares R1/R2. Para incluir "
          f"{code('sample_type')} ou amostras single-end, edite o CSV antes de iniciar."),
        *callout("Samplesheet e metadados são arquivos diferentes",
                 "A samplesheet descreve arquivos e referências para executar o pipeline. O "
                 "template_metadata descreve informações epidemiológicas, laboratoriais e de "
                 "submissão."),
    ]


def s_opcionais():
    return [
        H1("Etapas opcionais e bancos"),
        *table(["Opção", "Ative quando", "O que precisa"], [
            ["Nextclade", "Precisa de clado, linhagem, genótipo ou QC específico",
             "Dataset correto; no Single, informe o alias"],
            ["BLAST", "Deseja confirmar a identidade do consenso",
             "Internet e espaço na primeira construção/atualização"],
            ["Kraken2", "Deseja composição taxonômica das leituras", "Banco Kraken2 já presente"],
            ["Depleção do hospedeiro", "Deseja remover leituras humanas antes do alinhamento",
             "Kraken2 ativo e banco compatível"],
            ["SnpEff / SnpSift", "Deseja anotação funcional das variantes, em aba própria",
             "GFF3 da mesma referência; amostras sem GFF3 são puladas"],
        ], [0.22, 0.43, 0.35]),
        H2("Aliases Nextclade"),
        *table(["Vírus", "Aliases aceitos"], [
            ["SARS-CoV-2", "sars-cov-2, sarscov2, covid"],
            ["Dengue (todos)", "dengue, denv"],
            ["Dengue por sorotipo", "denv1 a denv4 (também denv-1 a denv-4)"],
            ["Chikungunya", "chikv, chikungunya"],
            ["VSR", "rsv-a, rsva, rsv-b, rsvb"],
            ["Oropouche (L, M e S)", "oropouche, orov"],
            ["Zika", "zika, zikv"],
            ["Febre amarela", "yellow-fever, yfv"],
        ], [0.3, 0.7]),
        P("Um nome com barra, como nextstrain/sars-cov-2/wuhan-hu-1/orfs, é usado como dataset "
          "literal. Para VSR no modo Single, escolha rsv-a ou rsv-b conforme a hipótese; revise "
          "conflitos depois."),
        H2("BLAST"),
        P("O RefSeq Viral é baixado e construído automaticamente. O banco permanece em cache e é "
          "reutilizado; é reconstruído quando passa do limite de idade configurado (7 dias)."),
        H2("Kraken2"),
        P("O banco não acompanha a instalação. Selecione a pasta raiz de um banco válido. A "
          "visualização Krona e a triagem taxonômica dependem dessa etapa."),
        *callout("Não ative por rotina sem necessidade",
                 "Cada opção acrescenta tempo, armazenamento e pontos de interpretação. Ative as "
                 "análises previstas no protocolo do lote.", "warn"),
    ]


def s_parametros():
    return [
        H1("Parâmetros avançados"),
        *table(["Parâmetro", "Padrão", "Como interpretar"], [
            ["Cobertura mínima", "20", "Profundidade mínima para chamar uma base; abaixo, recebe N."],
            ["Frequência do consenso", "0,75", "Fração mínima do alelo para entrar no consenso."],
            ["Frequência das variantes", "0,25", "Fração mínima no TSV e VCF; não altera o consenso."],
            ["Comprimento mínimo após o corte", "30 pb",
             "Leituras menores são descartadas após corte de primers/qualidade."],
            ["Qualidade da base", "20", "Q20 corresponde aproximadamente a 1% de probabilidade de erro."],
            ["Qualidade de mapeamento", "20", "Filtra alinhamentos pouco confiáveis."],
        ], [0.33, 0.12, 0.55]),
        H2("Recursos computacionais sugeridos"),
        *table(["RAM física", "Memória na WebTool", "CPUs"], [
            ["16 GB", "8 a 12 GB", "4 a 8"],
            ["32 GB", "16 a 24 GB", "8 a 12"],
            ["64 GB ou mais", "24 a 48 GB", "12 a 16"],
        ], [0.34, 0.33, 0.33]),
        *callout("Primeira execução",
                 "Mantenha os padrões. Altere limiares somente com protocolo validado, "
                 "justificativa e registro da decisão."),
    ]


def s_revisar():
    return [
        H1("Revisar e iniciar a análise"),
        P("O painel <b>Resumo da execução</b> mostra as escolhas e o comando Nextflow equivalente."),
        H2("Checklist antes de clicar"),
        *bullets([
            "Ambiente local está operacional.",
            "Nome da execução identifica o lote.",
            "FASTQs e referência pertencem ao mesmo lote e vírus.",
            "BED de primers informado para dados de amplicons, com os mesmos nomes de sequência "
            "da referência.",
            "No modo Mixed, a contagem de amostras por vírus do gerador está correta.",
            "Metadados usam Código Amostra compatível.",
            "Pasta de resultados tem espaço livre.",
            "Dataset Nextclade e banco Kraken2 foram informados quando necessários.",
            "CPUs e memória são compatíveis com o computador.",
        ]),
        H2("Iniciar"),
        P("Clique em <b>Iniciar análise</b>. Se outra execução estiver ativa, a nova pode entrar "
          "na fila. Mantenha o computador e o aplicativo ligados; evite suspensão."),
        H2("Reprodutibilidade"),
        P("Copie o comando mostrado no resumo para o registro do lote. O pipeline também salva "
          f"timeline, relatório, trace e DAG em {code('pipeline_info/')}."),
    ]


def s_acompanhar():
    return [
        H1("Acompanhar as execuções"),
        *table(["Elemento", "Significado"], [
            ["Progresso", "Estimativa baseada nas tarefas reconhecidas no log"],
            ["Etapas", "Validação, qualidade, taxonomia, alinhamento, consenso, classificação e relatórios"],
            ["Terminal", "Saída recente do Nextflow e mensagens de erro/aviso"],
            ["Na fila", "Aguardará a execução ativa"],
            ["Parar análise", "Interrompe as tarefas; use somente quando necessário"],
            ["Lixeira", "Remove o item do histórico; os resultados em disco são preservados"],
        ], [0.25, 0.75]),
        H2("Se parecer parada"),
        *bullets([
            "Leia a última linha do terminal.",
            "Downloads e construção de bancos podem levar bastante tempo.",
            "Confira internet, espaço em disco e uso de memória.",
            "Não clique várias vezes em Iniciar análise.",
        ]),
        *callout("Alertas de tipagem",
                 f"Procure mensagens iniciadas por {code('WARNING: Amostra ...')} quando metadados, "
                 "Nextclade e BLAST não concordarem.", "warn"),
    ]


def s_resultados():
    return [
        H1("Resultados produzidos"),
        *table(["Resultado", "Uso principal"], [
            ["&lt;virus&gt;_dashboard.html", "Resumo visual: QC, amplicons, CDS, variantes, tipagem e taxonomia."],
            ["consensus/", "FASTA individual e multi-FASTA."],
            ["variants/*.tsv e *.vcf", "Variantes por amostra e VCF para reanálise padronizada."],
            ["amplicon_coverage/*.tsv", "Profundidade, breadth e dropout por amplicon quando há BED."],
            ["coding_qc/*.tsv", "Comprimento de CDS, stops internos e contigs ausentes quando há GFF3."],
            ["metadata_&lt;virus&gt;.xlsx",
             "Metadados, métricas (reads, profundidade, cobertura), tipagem e Nome da Sequencia. "
             "Alertas de tipagem ficam no log."],
            ["gisaid/*.xls + *.fasta", "Pacote de submissão para amostras elegíveis."],
            ["multiqc/", "Controle de qualidade agregado."],
            ["pipeline_info/", "Parâmetros, versões e rastreabilidade."],
        ], [0.3, 0.7]),
        H2("Estrutura resumida"),
        *code_block("resultados/\n"
                    "    denv2/\n"
                    "        denv2_dashboard.html\n"
                    "        metadata_denv2.xlsx\n"
                    "        consensus/   variants/   consensus_qc/\n"
                    "        amplicon_coverage/   coding_qc/\n"
                    "        nextclade/   blast/   kraken2/   krona/\n"
                    "        gisaid/\n"
                    "    multiqc/\n"
                    "    pipeline_info/"),
        P("No modo Mixed, cada vírus recebe sua própria pasta, com o nome da coluna virus."),
        *callout("Abas e pastas condicionais",
                 "Amplicons requer BED; Coding QC requer GFF3; BLAST, Nextclade, SnpEff e Taxonomy "
                 "aparecem quando ativados. A ausência de uma aba pode significar apenas que a "
                 "análise não foi solicitada."),
    ]


def s_gisaid():
    return [
        H1("Planilha e FASTA para GISAID"),
        P("Para SARS-CoV-2, Dengue, Chikungunya, Oropouche e VSR, o pipeline pode produzir uma "
          "planilha baseada no template oficial e um FASTA com nomes correspondentes."),
        H2("Condições para uma amostra entrar"),
        *bullets([
            "Código Amostra associado a um consenso.",
            "Data Coleta válida.",
            "Submissor, Lab_Origem, Lab_Submissão, Endereço, Autores e Código da Região preenchidos.",
            "Sorotipo Dengue ou Subtipo VSR resolvido quando aplicável.",
            "Nome da Sequencia preenchido e idêntico ao campo Virus name do GISAID.",
        ]),
        H2("Arquivos"),
        *code_block("<virus>/gisaid/<virus>_GISAID_submission.xls\n"
                    "<virus>/gisaid/<virus>_GISAID_submission.fasta"),
        *callout("Antes do envio",
                 "Abra a planilha, confira cada amostra, compare o nome da sequência com o FASTA e "
                 "siga as regras atuais do GISAID. A geração automática reduz trabalho, mas não "
                 "substitui a revisão do laboratório.", "warn"),
        H2("Campo Subtype/Serotype"),
        P("Dengue recebe DENV1 a DENV4 no campo Serotype. VSR recebe A ou B no campo Subtype. "
          "SARS-CoV-2, Chikungunya e Oropouche não usam esse campo nos templates tratados pela "
          "ferramenta."),
    ]


def s_interpretacao():
    return [
        H1("Interpretação inicial dos resultados"),
        *table(["Indicador", "Pergunta", "Sinal de atenção"], [
            ["Reads", "Restaram leituras suficientes?", "Queda muito grande após filtragem"],
            ["Cobertura", "Quanto do genoma ficou coberto?", "Regiões extensas sem cobertura"],
            ["Profundidade", "As posições foram observadas repetidamente?", "Baixa ou muito irregular"],
            ["Ns", "Há muitas bases indefinidas?", "Pode indicar baixa cobertura ou referência inadequada"],
            ["Amplicons", "Algum amplicon ficou abaixo do esperado?", "Dropout repetido no mesmo amplicon"],
            ["Nextclade", "Classificação e QC são coerentes?", "Dataset incompatível ou muitos avisos"],
            ["BLAST", "O melhor hit confirma o esperado?", "Espécie/sorotipo divergente"],
            ["Kraken2", "A composição é plausível?", "Hospedeiro ou contaminante dominante"],
            ["Aviso de tipagem (log)", "As fontes concordam?", "Qualquer alerta exige revisão"],
        ], [0.22, 0.4, 0.38]),
        *callout("Responsabilidade técnica",
                 "A liberação deve seguir o protocolo validado, controles da corrida e revisão por "
                 "profissional responsável. O software organiza evidências e rastreabilidade."),
    ]


def s_manutencao():
    return [
        H1("Internet, armazenamento e manutenção"),
        *table(["Item", "Persiste?", "Planejamento"], [
            ["FASTQs", "Sim, no local escolhido pelo usuário", "Manter cópia institucional"],
            ["Resultados", "Sim", "Fazer backup após revisão"],
            ["Nextflow work", "Sim, até limpeza manual",
             "Pode crescer muito; limpar somente após validar resultados"],
            ["BLAST RefSeq Viral", "Sim", "Reservar espaço e internet para atualizações"],
            ["Kraken2", "Sim, externo à ferramenta", "Pode ocupar muitos GB"],
            ["Ambientes Conda", "Sim", "Não apagar durante análises"],
            ["Catálogo de vírus e resources", "Reinstalados ao atualizar",
             "Se editou o catálogo, manter cópia fora da pasta do programa"],
        ], [0.24, 0.3, 0.46]),
        H2("Boas práticas"),
        *bullets([
            "Não mova FASTQs durante uma execução.",
            "Não desligue ou suspenda o computador.",
            "Copie consensos, planilhas e relatórios para armazenamento institucional.",
            "Registre versão, parâmetros e data da análise.",
            "Guarde referências, BEDs e GFF3 em uma pasta fixa e com versão identificada.",
        ]),
        *callout("Limpeza segura",
                 f"Só remova {code('work')} e caches depois de confirmar que todos os resultados "
                 "necessários foram publicados/copiados e que nenhuma execução será retomada com "
                 f"{code('-resume')}.", "warn"),
    ]


def s_problemas():
    return [
        H1("Solução de problemas"),
        *table(["Problema", "Ação recomendada"], [
            ["Serviço local indisponível", "Feche, abra novamente e aguarde; depois use o diagnóstico."],
            ["Nenhuma amostra encontrada", "Confirme pares R1/R2 e nomes dos arquivos."],
            ["Mixed ignorou um vírus",
             "O nome da subpasta não está no Catálogo de vírus; renomeie a subpasta ou acrescente "
             "a linha no catálogo."],
            ["Aviso file not found no modo Mixed",
             "A referência, o GFF3 ou o BED indicado no catálogo não existe. Corrija o caminho "
             "no catálogo ou reinstale para restaurar a pasta resources."],
            ["Cobertura por amplicon vazia ou primers não cortados",
             "Confira se a primeira coluna do BED tem o mesmo nome de sequência do FASTA."],
            ["Nextclade impede iniciar", "Informe um alias válido; no VSR Single, use rsv-a ou rsv-b."],
            ["Kraken2 falha", "Selecione a raiz de um banco completo e compatível."],
            ["BLAST demora", "A primeira construção/atualização pode ser longa; mantenha internet e espaço."],
            ["Muitos Ns", "Revise MultiQC, cobertura, referência e controles."],
            ["Janela de seleção atrás do app",
             "Instale a versão atual; o seletor de pasta foi ajustado para primeiro plano."],
            ["Ubuntu não abre", f"Execute {code('mk-viral-assembly --diagnose')} e consulte "
                                f"{code('~/.local/state/mk-viral-assembly/')}."],
            ["Windows não abre", f"Consulte {code('%LOCALAPPDATA%\\MK-Viral-Assembly\\launcher.log')}."],
            ["Aviso de tipagem no log", "Compare Nextclade, BLAST, referência, amostra e metadados."],
        ], [0.33, 0.67]),
        H2("Ubuntu"),
        *code_block("mk-viral-assembly --diagnose\nmk-viral-assembly --stop"),
        H2("Windows"),
        P("Use o ícone da bandeja para reabrir a interface ou visualizar o log. Se a preparação "
          "pediu reinicialização do Windows, reinicie antes de tentar novamente."),
    ]


def s_checklist():
    box = "[  ]"
    return [
        H1("Checklist final e glossário"),
        H2("Antes e depois"),
        *table([box, "Verificação"], [[box, t] for t in [
            "Todos os FASTQ têm R1 e R2 (ou estão marcados como single-end na samplesheet).",
            "Referência, BED e GFF3 são compatíveis e usam os mesmos nomes de sequência.",
            "No modo Mixed, o Catálogo de vírus aponta para arquivos existentes.",
            "Código Amostra coincide entre FASTQ/samplesheet/metadados.",
            "Nextclade, BLAST e Kraken2 foram configurados quando necessários.",
            "Execução terminou como Concluída.",
            "Cobertura, profundidade, Ns, amplicons, controles e alertas foram revisados.",
            "Planilha e FASTA GISAID foram conferidos antes da submissão.",
            "Resultados foram copiados para backup institucional.",
        ]], [0.08, 0.92]),
        H2("Glossário essencial"),
        *table(["Termo", "Explicação simples"], [
            ["FASTQ", "Leituras do sequenciamento e qualidades"],
            ["R1/R2", "Duas leituras do mesmo fragmento paired-end"],
            ["Referência", "Genoma usado como guia"],
            ["BED de primers", "Posições dos primers na referência, usadas para cortá-los"],
            ["GFF3", "Anotação das regiões codificantes da referência"],
            ["Samplesheet", "Tabela que liga cada amostra a seus FASTQs e referências"],
            ["Catálogo de vírus", "Tabela com referência, BED, GFF3 e dataset de cada vírus"],
            ["Cobertura", "Percentual do genoma com profundidade suficiente"],
            ["Profundidade", "Número de leituras por posição"],
            ["Consenso", "Sequência viral reconstruída"],
            ["Nextclade", "Classificação e QC específico por vírus"],
            ["BLAST", "Comparação do consenso com banco de sequências"],
            ["Kraken2", "Classificação taxonômica das leituras"],
            ["Nextflow", "Mecanismo que coordena o pipeline"],
        ], [0.27, 0.73], font_size=8),
        *callout("Documentação oficial",
                 f"{link(REPO, 'github.com/nascimento-jean/MK-Viral-Assembly')} \u00b7 README, "
                 "PARAMETERS.md e guia de instalação atualizado."),
    ]


def s_dash_amplicons():
    return [
        H1("Dashboard: Amplicons"),
        H2("O que esta aba responde?"),
        P("Mostra se cada região amplificada atingiu cobertura suficiente. O cálculo usa o BED de "
          "primers e a profundidade por posição."),
        *table(["Coluna", "Interpretação"], [
            ["Mean depth", "Profundidade média no intervalo."],
            ["Minimum depth", "Menor profundidade; pode ser baixa em poucas posições."],
            ["Breadth at min depth", f"Fração que alcançou {code('--min_cov')}; 1,00 significa 100%."],
            ["Dropout", f"YES quando a breadth fica abaixo de {code('--amplicon_min_breadth')} (0,90)."],
        ], [0.28, 0.72]),
        *callout("Como pode existir consenso com dropout?",
                 "O consenso é chamado posição por posição. Pode haver cobertura da sobreposição "
                 "de amplicons vizinhos. Posições insuficientes viram N; interprete dropout junto "
                 "com completude, Ns e cobertura."),
        *callout(f"Correção da v{VERSION}",
                 f"{code('NC_001477')} e {code('NC_001477.1')} são reconhecidos como o mesmo acesso "
                 "quando a correspondência é única, evitando falsos valores zerados. Ainda assim, "
                 "mantenha o BED com o mesmo nome de sequência da referência: o corte de primers "
                 "depende dessa compatibilidade.", "warn"),
    ]


def s_dash_coding():
    return [
        H1("Dashboard: Coding QC e Variant Calls"),
        H2("Coding QC"),
        P("Compara o consenso com as regiões CDS do GFF3."),
        *table(["Resultado", "Significado"], [
            ["OK", "Comprimento compatível com códons, sem stop interno e contig encontrado."],
            ["Length not multiple of 3", "CDS não divisível por três; confira GFF3, coordenadas e indels."],
            ["Internal stops", "Stop antes do final; pode refletir mutação, indel, Ns/erros ou "
                               "anotação incompatível."],
            ["Missing contig", "O contig do GFF3 não foi encontrado."],
        ], [0.3, 0.7]),
        *callout("REVIEW não é rejeição automática",
                 "Confirme a compatibilidade entre FASTA, GFF3 e referência e avalie a sequência "
                 "antes de liberar.", "warn"),
        H2("Variant Calls"),
        P(f"Apresenta variantes acima de {code('--variant_min_freq')} e disponibiliza VCF. O "
          f"limiar é independente de {code('--consensus_min_freq')}; uma variante subconsenso "
          "pode aparecer no VCF sem alterar a base principal do consenso."),
    ]


def s_dash_blast():
    return [
        H1("Dashboard: BLAST e leitura integrada"),
        H2("BLAST \u2014 confirmação de espécie"),
        P("Compara cada consenso com o RefSeq Viral. Observe espécie, acesso, identidade, "
          "cobertura e E-value."),
        *table(["Status", "Interpretação"], [
            ["OK", "O BLAST executou; avalie os hits e seus valores."],
            ["NO_CONSENSUS", "Nenhuma sequência consenso estava disponível."],
            ["BLAST_FAILED", "Falha da execução ou do banco; consulte o log."],
        ], [0.28, 0.72]),
        *callout(f"Correção da v{VERSION}",
                 "Consensos preparados pelo Nextflow como links internos são seguidos "
                 "corretamente, restabelecendo o BLAST em Single e Mixed Virus Analysis.", "warn"),
        H2("Leitura integrada"),
        *[Paragraph(check_text(t), ST["bullet"], bulletText=f"{i}.") for i, t in enumerate([
            "Confirme Run Validation, reads e MultiQC.",
            "Revise completude, profundidade e Ns.",
            "Confira amplicons e cobertura.",
            "Revise Coding QC, variantes e mutações.",
            "Compare Nextclade, BLAST e metadados.",
            "Depois avalie liberação e GISAID.",
        ], 1)],
        Spacer(1, 6),
        *table(["Instaladores", "Download"], [
            ["Windows 10/11", link(URL_EXE, "MK-Viral-Assembly-Setup.exe")],
            ["Ubuntu 22.04/24.04", link(URL_DEB, DEB)],
        ], [0.35, 0.65]),
    ]


SECTIONS = [s_apresentacao, None, s_novidades, s_instalacao, s_windows, s_ubuntu,
            s_primeira_abertura, s_cli, s_entradas, s_catalogo, s_metadados, s_campos1,
            s_campos2, s_exemplos, s_tipagem, s_interface, s_single, s_mixed, s_samplesheet,
            s_opcionais, s_parametros, s_revisar, s_acompanhar, s_resultados, s_gisaid,
            s_interpretacao, s_manutencao, s_problemas, s_checklist, s_dash_amplicons,
            s_dash_coding, s_dash_blast]


def build(out):
    Heading.counter = 0
    story = [NextPageTemplate("body"), PageBreak()]
    for i, section in enumerate(SECTIONS):
        if i:
            story.append(PageBreak())
        if section is None:   # sumário
            story += [H1("Sumário clicável"),
                      P("Clique em uma seção para ir diretamente ao conteúdo correspondente."),
                      toc_block()]
        else:
            story += section()
    doc = TutorialDoc(out)
    doc.multiBuild(story)
    return doc.page


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=os.path.join(ROOT, "Tutorial_MK-Viral-Assembly_PT-BR.pdf"))
    args = ap.parse_args()
    pages = build(args.out)
    print(f"PDF gerado: {args.out} ({pages} páginas)")


if __name__ == "__main__":
    main()
