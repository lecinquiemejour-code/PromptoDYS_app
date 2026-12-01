# Couche domaine

Règles métier et cas d'usage : `note.py`, `report.py`, `documents.py`, `processing.py`, `ports.py`, `log_marks.py`.

- N'importe aucune autre couche ni `promptodys.app`, et aucune bibliothèque d'interface ou d'infrastructure (`tkinter`, `sv_ttk`, `eel`, `google`, `reportlab`) : contrat import-linter.
- pyright en mode **strict** sur ce dossier : tout est annoté, aucune bibliothèque tierce.
- Toute logique doit se tester sans interface, réseau ni disque : soit une fonction pure (comme `documents.prepare_save_path()`), soit un cas d'usage qui reçoit ses dépendances par les ports (comme `processing.process_note()`).
- [ports.py](ports.py) définit les `Protocol` `Editor`, `AIModel`, `DocumentStore` et les données échangées. Changer un port touche aussi les adaptateurs de `infrastructure/` et les faux de `tests/domain/conftest.py`.
- [log_marks.py](log_marks.py) est ici pour que toutes les couches puissent l'importer ; il ne décrit que des marques, pas de destination.
- La section « Note d'origine » du résultat est ajoutée par Python (`note.append_original_note()`), pas par Gemini, pour économiser des jetons.
- Lignes vides : seule la note d'origine ajoutée est compactée. Ne pas reproposer de nettoyer les lignes vides de la note corrigée côté Python : essayé puis abandonné, elles sont déjà perdues ou déformées par l'éditeur React avant d'arriver à Python.
