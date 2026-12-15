from reportlab.platypus import Paragraph

from promptodys.infrastructure import pdf_report


def test_clean_html_tags_remplace_marqueurs_bold():
    """Les marqueurs __BOLD_n__ deviennent des séparateurs Markdown."""
    assert pdf_report.clean_html_tags("a __BOLD_1__ b __BOLD_42__") == "a --- b ---"


def test_clean_html_tags_supprime_span():
    """Les balises <span> de l'éditeur (couleurs) sont retirées, le texte reste."""
    texte = '### <span style="color: #3399ff;">Titre</span>'
    assert pdf_report.clean_html_tags(texte) == "### Titre"


def test_clean_html_tags_supprime_emojis():
    """Les émojis que reportlab ne sait pas afficher sont retirés."""
    resultat = pdf_report.clean_html_tags("✅ Fait 🚀 vite 📝 ✂️")
    assert not any(emoji in resultat for emoji in "✅🚀📝✂\ufe0f")
    assert "Fait" in resultat and "vite" in resultat


def test_clean_html_tags_echappe_caracteres_speciaux():
    """&, < et > sont échappés pour le mini-HTML de reportlab."""
    assert pdf_report.clean_html_tags("a < b & c > d") == "a &lt; b &amp; c &gt; d"


def test_clean_html_tags_garde_balises_autorisees():
    """<b>, <i> et <u> sont conservées."""
    texte = "<b>gras</b> <i>italique</i> <u>souligné</u>"
    assert pdf_report.clean_html_tags(texte) == texte


def _report(**overrides):
    values = {
        "original_note": "Note brute",
        "step_logs": ["ÉTAPE 1"],
        "ai_stream": "réflexion",
        "processed_note": "# Note\n**Corrigée** et *relue*\n- point",
        "correction_debrief": "Débrief",
        "token_stats": {"input": 10, "output": 20, "thinking": 5, "total": 35},
    }
    return values | overrides


def test_generate_pdf_writes_a_pdf_file(tmp_path):
    """Le Markdown du rapport donne un vrai fichier PDF."""
    pdf_path = str(tmp_path / "rapport.pdf")
    assert pdf_report.generate_pdf("# Titre\n## Section\ntexte **gras**\n```\ncode\n```", pdf_path) == pdf_path
    assert (tmp_path / "rapport.pdf").read_bytes().startswith(b"%PDF")


def test_generate_pdf_returns_none_on_error(tmp_path):
    """Un chemin impossible à écrire ne lève pas d'exception : None."""
    assert pdf_report.generate_pdf("# Titre", str(tmp_path / "absent" / "rapport.pdf")) is None


def test_save_report_creates_timestamped_pdf_in_reports_dir(tmp_path, monkeypatch):
    """Le rapport est rangé dans reports/, sous un nom horodaté."""
    reports_dir = tmp_path / "reports"
    monkeypatch.setattr(pdf_report.config, "REPORTS_DIR", str(reports_dir))

    pdf_path = pdf_report.save_report(**_report())

    [pdf_file] = reports_dir.iterdir()
    assert pdf_path == str(pdf_file)
    assert pdf_file.name.startswith("rapport_complet_") and pdf_file.suffix == ".pdf"


def test_save_report_without_processed_note_produces_nothing(tmp_path, monkeypatch):
    """Sans note traitée, aucun rapport n'est produit."""
    reports_dir = tmp_path / "reports"
    monkeypatch.setattr(pdf_report.config, "REPORTS_DIR", str(reports_dir))

    assert pdf_report.save_report(**_report(processed_note="  ")) is None
    assert not reports_dir.exists()


def _paragraphs(markdown):
    """(style, texte) de chaque paragraphe produit, sans les espacements."""
    return [
        (flowable.style.name, flowable.text)
        for flowable in pdf_report.markdown_to_flowables(markdown)
        if isinstance(flowable, Paragraph)
    ]


def test_puce_avec_gras():
    """Le gras s'applique aussi dans les puces (métadonnées du rapport)."""
    assert _paragraphs("- **Input tokens :** 10") == [("CustomList", "• <b>Input tokens :</b> 10")]


def test_listes_numerotees():
    """1. et 1) sont des éléments de liste, avec le retrait des puces, numéro gardé, mise en forme appliquée."""
    assert _paragraphs("1. un\n2) **deux**") == [("CustomList", "1. un"), ("CustomList", "2) <b>deux</b>")]


def test_nombre_sans_espace_n_est_pas_une_liste():
    """Un nombre décimal ou une date en début de ligne reste du texte normal."""
    assert _paragraphs("3.14 est une approximation de pi") == [("CustomNormal", "3.14 est une approximation de pi")]


def test_italique():
    """*texte* passe en italique, y compris collé à une ponctuation."""
    assert _paragraphs("Note *relue* hier") == [("CustomNormal", "Note <i>relue</i> hier")]
    assert _paragraphs("(*relue*).") == [("CustomNormal", "(<i>relue</i>).")]


def test_etoiles_des_maths_ne_sont_pas_de_l_italique():
    """Les multiplications gardent leurs étoiles : collées à un mot ou à un chiffre, ou entourées d'espaces."""
    assert _paragraphs("a*b*c") == [("CustomNormal", "a*b*c")]
    assert _paragraphs("2*3*4 = 24") == [("CustomNormal", "2*3*4 = 24")]
    assert _paragraphs("2 * 3 * 4 = 24") == [("CustomNormal", "2 * 3 * 4 = 24")]
    assert _paragraphs("$x*y*z$") == [("CustomNormal", "$x*y*z$")]


def test_etoiles_des_puissances_ne_sont_pas_du_gras():
    """2**3 (puissance, notation informatique) garde ses étoiles : collées à un chiffre, ou entourées d'espaces."""
    assert _paragraphs("2**3 = 8 et 3**2 = 9") == [("CustomNormal", "2**3 = 8 et 3**2 = 9")]
    assert _paragraphs("2 ** 3 = 8 et 3 ** 2 = 9") == [("CustomNormal", "2 ** 3 = 8 et 3 ** 2 = 9")]


def test_gras_colle_a_une_ponctuation():
    """Le gras reste appliqué entre parenthèses, après une apostrophe et avant une ponctuation."""
    assert _paragraphs("(**1. Les définitions**)") == [("CustomNormal", "(<b>1. Les définitions</b>)")]
    assert _paragraphs("l'**hypoténuse** :") == [("CustomNormal", "l'<b>hypoténuse</b> :")]


def test_produit_de_parentheses_n_est_pas_de_l_italique():
    """(x+1)*(x+2)*(x+3) garde ses étoiles : pas d'italique qui commence après ) ou finit avant (."""
    assert _paragraphs("(x+1)*(x+2)*(x+3) on develope") == [("CustomNormal", "(x+1)*(x+2)*(x+3) on develope")]
    assert _paragraphs("(a+b)*c*(a-b)") == [("CustomNormal", "(a+b)*c*(a-b)")]


def test_italique_d_une_parenthese():
    """Une parenthèse entière peut être en italique."""
    assert _paragraphs("voir *(remarque)* ici") == [("CustomNormal", "voir <i>(remarque)</i> ici")]


def test_gras_et_italique_ensemble():
    """Le gras n'est pas abîmé par la règle de l'italique."""
    assert _paragraphs("**gras** et *italique*") == [("CustomNormal", "<b>gras</b> et <i>italique</i>")]


def test_titre_avec_gras():
    """Le gras s'applique aussi dans les titres."""
    assert _paragraphs("## **Important**") == [("CustomHeading1", "<b>Important</b>")]


def test_clean_html_tags_supprime_tous_les_emojis():
    """Tout émoji disparaît, y compris le 😉 du prompt, ceux des logs, et les caractères invisibles qui les
    assemblent (sélecteur de variante U+FE0F, teinte de peau, drapeau) : Helvetica en ferait des carrés noirs."""
    resultat = pdf_report.clean_html_tags("erreurs ! 😉 🟢 ⛔ ⏳ ⚠️ 🖼️ 👍🏽 🇫🇷")
    assert resultat.split() == ["erreurs", "!"]


def test_clean_html_tags_garde_fleches_symboles_maths_et_accents():
    """Les caractères qu'Helvetica affiche (flèches, maths, accents) ne sont pas pris pour des émojis."""
    texte = "→ π √ ≤ ≥ × ÷ ∞ é è à ç œ « » … – —"
    assert pdf_report.clean_html_tags(texte) == texte


def test_bloc_tilde_rendu_tel_quel():
    """Un bloc ~~~ donne un seul paragraphe (un seul cadre), où rien n'est interprété :
    ni titre, ni puce, ni italique."""
    markdown = "~~~\n# pas un titre\n- pas une puce\n*pas italique*\n~~~\nfin"
    assert _paragraphs(markdown) == [
        ("CustomCode", "# pas un titre<br/>- pas une puce<br/>*pas italique*"),
        ("CustomNormal", "fin"),
    ]


def test_bloc_garde_les_lignes_vides_interieures():
    """Les lignes vides du milieu sont gardées, celles du début et de la fin retirées."""
    assert _paragraphs("~~~\n\nl1\n\nl2\n\n~~~") == [("CustomCode", "l1<br/><br/>l2")]


def test_bloc_vide_ne_produit_rien():
    """Un bloc sans texte ne donne pas de cadre vide."""
    assert _paragraphs("~~~\n\n~~~") == []


def test_bloc_non_ferme_est_rendu():
    """Un bloc ouvert jusqu'à la fin du texte est rendu quand même."""
    assert _paragraphs("```\nl1") == [("CustomCode", "l1")]


def test_bloc_ferme_seulement_par_sa_cloture():
    """Une clôture ``` dans un bloc ~~~ est du texte et ne ferme pas le bloc."""
    markdown = "~~~\n```\n# toujours brut\n~~~\n# Titre"
    assert _paragraphs(markdown) == [
        ("CustomCode", "```<br/># toujours brut"),
        ("CustomTitle", "Titre"),
    ]


def test_bloc_backticks_toujours_gere():
    """Les blocs ``` (que Gemini peut écrire) restent rendus tels quels, en un seul cadre."""
    assert _paragraphs("```\n- brut\nl2\n```") == [("CustomCode", "- brut<br/>l2")]


def test_bloc_long_tient_sur_plusieurs_pages(tmp_path):
    """Un long bloc (flux de l'IA) est coupé entre les pages au lieu de faire échouer le PDF."""
    markdown = "~~~\n" + "\n".join(f"ligne {i}" for i in range(500)) + "\n~~~"
    assert pdf_report.generate_pdf(markdown, str(tmp_path / "long.pdf")) is not None
