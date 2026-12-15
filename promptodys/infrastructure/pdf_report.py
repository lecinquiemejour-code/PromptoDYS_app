"""Rapport PDF de la session, généré avec ReportLab.

Le contenu est assemblé en Markdown par le domaine (report.build_report_markdown), puis reparsé ici
ligne à ligne pour obtenir les éléments ReportLab. Ce reparsage est provisoire : R8 prévoit de
construire les éléments directement depuis les données.

Le PDF est en Helvetica. Pour un caractère qui manque à Helvetica et à ses polices de secours (Symbol,
ZapfDingbats), ReportLab dessine un carré noir : les émojis sont donc retirés.
"""

import logging
import os
import re
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Flowable, Paragraph, SimpleDocTemplate, Spacer

from promptodys.domain import log_marks, note, ports, report
from promptodys.infrastructure import config

_logger = logging.getLogger(__name__)

# Émojis et caractères invisibles qui les assemblent (sélecteurs de variante, liaison, touche, drapeaux).
# Les flèches (U+2190-21FF) et les opérateurs mathématiques (U+2200-22FF), que Symbol affiche, restent.
_EMOJI_PATTERN = re.compile(
    "["
    "\U0001f000-\U0001faff"  # pictogrammes, visages, drapeaux, teintes de peau
    "\u2600-\u27bf"  # symboles divers et dingbats (✅ ❌ ⛔ ⚠ ✂)
    "\u2b00-\u2bff"  # ⭐ ⬆...
    "\u231a\u231b\u2328\u23cf\u23e9-\u23f3\u23f8-\u23fa"  # émojis du bloc technique (⏳ ⌛)
    "\ufe0e\ufe0f\u200d\u20e3"
    "\U000e0020-\U000e007f"
    "]"
)

# Clôture d'un bloc à rendre tel quel : ``` (Gemini) ou ~~~ (sections brutes du rapport)
_FENCE_PATTERN = re.compile(r"^(```|~~~)")

# Gras et italique. Règle de Markdown : les étoiles ouvrantes ne sont pas suivies d'un espace, les fermantes pas
# précédées d'un espace (2 * 3 * 4 et 2 ** 3 gardent leurs étoiles). Plus stricte que Markdown : pas de mise en forme
# au milieu d'un mot, comme pour _, pour que a*b*c, 2*3*4, $x*y*z$ et 2**3 gardent leurs étoiles. L'italique ne
# commence pas non plus juste après ) et ne finit pas juste avant ( : (x+1)*(x+2)*(x+3) est un produit.
# Même règle dans l'éditeur (promptoDYS_editor, markdownConverter.js).
_BOLD_PATTERN = re.compile(r"(?<![\w*])\*\*(?![\s*])([^*\n]+?)(?<![\s*])\*\*(?![\w*])")
_ITALIC_PATTERN = re.compile(r"(?<![\w*)])\*(?![\s*])([^*\n]+?)(?<![\s*])\*(?![\w*(])")

# Élément de liste numérotée : « 1. » ou « 1) » suivi d'un espace (« 3.14 » n'en est pas un)
_NUMBERED_ITEM_PATTERN = re.compile(r"^\d+[.)]\s")


def clean_html_tags(text: str) -> str:
    """Supprime les balises HTML problématiques pour reportlab"""
    # Remplacer les marqueurs __BOLD_n__ par des séparateurs horizontaux MD
    text, bold_count = note.replace_bold_markers(text)
    if bold_count > 0:
        _logger.info(f"🔄 NETTOYAGE: {bold_count} marqueurs __BOLD_n__ remplacés par des séparateurs ---")

    # Supprimer les balises <span> avec styles
    text = re.sub(r"<span[^>]*>", "", text)
    text = re.sub(r"</span>", "", text)

    text = _EMOJI_PATTERN.sub("", text)

    # Nettoyer les caractères spéciaux
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

    # Remettre les balises autorisées
    text = text.replace("&lt;b&gt;", "<b>").replace("&lt;/b&gt;", "</b>")
    text = text.replace("&lt;i&gt;", "<i>").replace("&lt;/i&gt;", "</i>")
    text = text.replace("&lt;u&gt;", "<u>").replace("&lt;/u&gt;", "</u>")

    return text


def _inline_markup(text: str) -> str:
    """Gras (**texte**) puis italique (*texte*) en balises reportlab."""
    text = _BOLD_PATTERN.sub(r"<b>\1</b>", text)
    return _ITALIC_PATTERN.sub(r"<i>\1</i>", text)


def _verbatim_paragraph(lines: list[str], style: ParagraphStyle) -> Paragraph | None:
    """Les lignes d'un bloc brut en un seul paragraphe, donc un seul cadre, retours à la ligne gardés.
    Les lignes vides du début et de la fin sont retirées ; None si le bloc est vide."""
    cleaned = [clean_html_tags(line.rstrip()) for line in lines]
    while cleaned and not cleaned[0].strip():
        cleaned.pop(0)
    while cleaned and not cleaned[-1].strip():
        cleaned.pop()
    return Paragraph("<br/>".join(cleaned), style) if cleaned else None


def markdown_to_flowables(markdown: str) -> list[Flowable]:
    """Convertit le contenu Markdown en paragraphes reportlab"""

    # Styles reportlab
    styles = getSampleStyleSheet()

    # Styles personnalisés
    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontSize=16,
        textColor=colors.darkblue,
        spaceAfter=15,
        alignment=1,  # Centré
    )

    heading1_style = ParagraphStyle(
        "CustomHeading1",
        parent=styles["Heading1"],
        fontSize=12,
        textColor=colors.darkblue,
        spaceBefore=12,
        spaceAfter=8,
    )

    heading2_style = ParagraphStyle(
        "CustomHeading2",
        parent=styles["Heading2"],
        fontSize=10,
        textColor=colors.darkslategray,
        spaceBefore=10,
        spaceAfter=6,
    )

    normal_style = ParagraphStyle(
        "CustomNormal",
        parent=styles["Normal"],
        fontSize=9,  # Plus gros pour meilleure lisibilité
        spaceBefore=6,
        spaceAfter=6,
        leftIndent=0,
        rightIndent=0,
    )

    list_style = ParagraphStyle(
        "CustomList",
        parent=normal_style,
        leftIndent=12,
    )

    code_style = ParagraphStyle(
        "CustomCode",
        parent=normal_style,
        fontSize=9,  # Plus gros pour meilleure lisibilité
        fontName="Helvetica",  # Police normale au lieu de Courier
        backgroundColor=colors.lightblue,  # Couleur plus visible
        borderWidth=2,
        borderColor=colors.darkblue,
        leftIndent=15,
        rightIndent=15,
        spaceBefore=8,
        spaceAfter=8,
        borderPadding=10,  # Plus d'espace autour du texte
    )

    # Parsing simple du Markdown
    flowables: list[Flowable] = []
    # Bloc brut (``` ou ~~~) : sa clôture, None hors bloc, et ses lignes. Seule la même clôture le ferme.
    open_fence: str | None = None
    block_lines: list[str] = []

    for original_line in markdown.split("\n"):
        line = original_line.strip()
        fence = _FENCE_PATTERN.match(line)

        if open_fence is not None:
            if fence and fence.group(1) == open_fence:
                if paragraph := _verbatim_paragraph(block_lines, code_style):
                    flowables.append(paragraph)
                open_fence, block_lines = None, []
            else:
                block_lines.append(original_line)
            continue

        if not line:
            flowables.append(Spacer(1, 4))
            continue

        if fence:
            open_fence = fence.group(1)
            continue

        # Nettoyer les balises HTML pour PDF
        line_clean = clean_html_tags(line)

        # Titre principal (# )
        if line_clean.startswith("# "):
            flowables.append(Paragraph(_inline_markup(line_clean[2:].strip()), title_style))

        # Sous-titre niveau 1 (## )
        elif line_clean.startswith("## "):
            flowables.append(Paragraph(_inline_markup(line_clean[3:].strip()), heading1_style))

        # Sous-titre niveau 2 (### )
        elif line_clean.startswith("### "):
            flowables.append(Paragraph(_inline_markup(line_clean[4:].strip()), heading2_style))

        # Ligne de séparation (---)
        elif line_clean.startswith("---"):
            flowables.append(Spacer(1, 8))

        # Liste à puces (- ou *)
        elif line_clean.startswith("- ") or line_clean.startswith("* "):
            flowables.append(Paragraph(f"• {_inline_markup(line_clean[2:].strip())}", list_style))

        # Liste numérotée (1. ou 1)), numéro gardé
        elif _NUMBERED_ITEM_PATTERN.match(line_clean):
            flowables.append(Paragraph(_inline_markup(line_clean), list_style))

        # Texte normal
        else:
            line_final = _inline_markup(line_clean)
            if line_final.strip():  # Éviter les paragraphes vides
                flowables.append(Paragraph(line_final, normal_style))

    # Bloc jamais fermé : rendu quand même
    if open_fence is not None and (paragraph := _verbatim_paragraph(block_lines, code_style)):
        flowables.append(paragraph)

    return flowables


def generate_pdf(markdown: str, pdf_path: str) -> str | None:
    """Génère le PDF à partir du Markdown. Renvoie son chemin, None en cas d'erreur"""
    try:
        _logger.info("📁 ÉTAPE: Génération PDF avec reportlab...")

        doc = SimpleDocTemplate(
            pdf_path,
            pagesize=A4,
            rightMargin=0.5 * inch,
            leftMargin=0.5 * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.5 * inch,
        )
        doc.build(markdown_to_flowables(markdown))

        _logger.info(f"✅ SUCCÈS: Fichier .pdf créé → {pdf_path}")
        return pdf_path

    except Exception as e:
        _logger.error(f"❌ ÉCHEC: Erreur génération PDF → {e}", exc_info=True)
        _logger.info("💡 INFO: Tentative d'archivage PDF échouée")
        return None


def save_report(
    original_note: str,
    step_logs: list[str],
    ai_stream: str,
    processed_note: str,
    correction_debrief: str,
    token_stats: ports.AITokenStats | None = None,
) -> str | None:
    """Sauvegarde le rapport complet de la session en PDF, dans reports/.
    Renvoie le chemin du PDF, None si rien n'a été produit"""
    if not processed_note or not processed_note.strip():
        _logger.error("❌ ÉCHEC: Aucun contenu traité à sauvegarder, pas de rapport PDF")
        return None

    # Créer le dossier reports s'il n'existe pas
    os.makedirs(config.REPORTS_DIR, exist_ok=True)

    # Nom de fichier horodaté
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = os.path.join(config.REPORTS_DIR, f"rapport_complet_{timestamp}.pdf")

    _logger.info(f"💾 SAUVEGARDE: Création du fichier PDF {pdf_path}")

    # Contenu complet avec TOUS les logs
    _logger.info("🔧 ÉTAPE: Préparation du rapport complet...")
    markdown = report.build_report_markdown(
        original_note=original_note,
        step_logs=step_logs,
        ai_stream=ai_stream,
        processed_note=processed_note,
        correction_debrief=correction_debrief,
        token_stats=token_stats,
        model=config.GEMINI_MODEL,
        thinking_level=config.GEMINI_THINKING_LEVEL.value,
        generated_at=datetime.now(),
    )
    _logger.info("✅ SUCCÈS: Rapport complet préparé")

    pdf_path = generate_pdf(markdown, pdf_path)

    # Bilan final
    _logger.info("📊 BILAN SAUVEGARDE PDF:", extra=log_marks.SECTION)
    _logger.info("=" * 30)
    if pdf_path:
        _logger.info(f"✅ PDF      : {os.path.basename(pdf_path)}")
    else:
        _logger.error("❌ PDF      : ÉCHEC")
    _logger.info("=" * 30)

    return pdf_path
